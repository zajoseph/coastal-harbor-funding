"""Agency award lists for programs whose USAspending primes go to states (T2.2).

FWS Boating Infrastructure Grants (BIG, ALN 15.622): the prime recipient is the state
boating agency (CA Parks/DBW, Oregon State Marine Board, WA RCO), so the prime's
recipient county is the agency's headquarters, not the facility. This module builds a
facility-located BIG award table from:

- ``data/reference/fws_big_facilities.csv`` (hand-built, one row per Pacific BIG award:
  facility named in FWS's own USAspending award description, or on an FWS Tier 2 list,
  the facility's county, the BIG tier (1 / 2 / "not stated") and, since T2.2 part 2, the
  ``harbor_id`` the facility belongs to under the site rule, with ``harbor_basis``:
  a harbor ID, ``none`` (not an inventory harbor) or ``unlocated``); and
- the processed USAspending 15.622 subawards (subrecipient UEI and location), when the
  prime reports any.

Output rows use crosswalk_match's unified award shape, ``award_source`` =
``agency_list`` (facility row) or ``agency_list_sub`` (from a subaward). BIG's harbor rule
is "all (boating facilities)", so every row carries the harbor keyword flag.

    uv run python -m harborfund.ingest.agency_lists    # -> data/processed/agency_lists/

NFWF NCRF slates are not built here (reported pending in docs/coverage_check.md).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from harborfund import config
from harborfund.link import crosswalk_match as cm

BIG_FACILITIES = config.REFERENCE_DIR / "fws_big_facilities.csv"
USASPENDING_DIR = config.PROCESSED_DIR / "usaspending_competitive"
OUT_DIR = config.PROCESSED_DIR / "agency_lists"


def big_awards(facilities: pd.DataFrame, primes: pd.DataFrame, subs: pd.DataFrame) -> pd.DataFrame:
    """Facility-located BIG awards in the unified shape (see module docstring)."""
    pr = primes[primes["aln"] == "15.622"].drop_duplicates("award_id_fain")
    pr = pr.set_index("award_id_fain")
    sb = subs[(subs["aln"] == "15.622") & cm._bool(subs["in_scope"])]
    sb = sb[~cm.flag_duplicate_subaward_reports(sb)]
    rows = []
    for f in facilities.itertuples(index=False):
        fy = pd.to_numeric(f.fy, errors="coerce")
        s = sb[sb["prime_award_fain"] == f.award_id]
        if len(s):
            u = cm.unify_subawards(s)
            u["award_source"] = "agency_list_sub"
            u["program_id"] = "fws_big"
            u["harbor_kw_flag"] = True
            u["description"] = f.facility + " | " + u["description"].fillna("")
            u["amount_incomplete"] = False
            u["harbor_id_assigned"] = getattr(f, "harbor_id", "")
            u["big_tier"] = f.tier
            rows.append(u)
            continue
        if not f.county_fips:
            continue  # inland, statewide or unlocated: not in the coverage universe
        amt = (
            pd.to_numeric(pr.at[f.award_id, "total_obligated_amount"], errors="coerce")
            if f.award_id in pr.index
            else pd.NA
        )
        if pd.isna(amt):
            amt = None
        rows.append(
            pd.DataFrame(
                [
                    {
                        "award_id": f.award_id,
                        "award_source": "agency_list",
                        "program_id": "fws_big",
                        "fy": int(fy) if pd.notna(fy) else pd.NA,
                        "amount_nominal": amt,
                        "recipient_name": f.facility,
                        "uei": pd.NA,
                        "duns": pd.NA,
                        "recipient_state": f.state,
                        "recipient_county": f.county_fips,
                        "pop_state": f.state,
                        "pop_county": f.county_fips,
                        "pop_city": pd.NA,
                        "description": f.facility,
                        "harbor_kw_flag": True,
                        "earmark_candidate_year": False,
                        "geo_match_basis": "facility",
                        "prime_award_id": f.award_id if f.award_id in pr.index else pd.NA,
                        "amount_incomplete": amt is None or amt <= 0,
                        "harbor_id_assigned": getattr(f, "harbor_id", ""),
                        "big_tier": f.tier,
                    }
                ]
            )
        )
    out = pd.concat(rows, ignore_index=True)
    out["fy"] = pd.to_numeric(out["fy"], errors="coerce").astype("Int64")
    return out


def run(out_dir: Path | None = None) -> dict:
    out_dir = out_dir or OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    fac = pd.read_csv(BIG_FACILITIES, dtype=str, keep_default_na=False)
    primes = pd.read_csv(USASPENDING_DIR / "prime_awards.csv", dtype=str, low_memory=False)
    subs = pd.read_csv(USASPENDING_DIR / "subawards.csv", dtype=str, low_memory=False)
    big = big_awards(fac, primes, subs)
    big.to_csv(out_dir / "fws_big_awards.csv", index=False)
    summary = {
        "fws_big_rows": len(big),
        "by_source": big["award_source"].value_counts().to_dict(),
        "amount_incomplete": int(big["amount_incomplete"].sum()),
        "facility_rows_in_reference": len(fac),
        "facility_rows_located": int((fac["county_fips"] != "").sum()),
        "facility_rows_by_harbor_assignment": {
            "harbor": int(
                (~fac.get("harbor_id", pd.Series(dtype=str)).isin(["none", "unlocated"])).sum()
            ),
            "none": int((fac.get("harbor_id", pd.Series(dtype=str)) == "none").sum()),
            "unlocated": int((fac.get("harbor_id", pd.Series(dtype=str)) == "unlocated").sum()),
        },
        "facility_rows_by_tier": fac["tier"].value_counts().to_dict(),
    }
    (out_dir / "agency_lists_log.json").write_text(json.dumps(summary, indent=2))
    return summary


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    print(json.dumps(run(args.out_dir), indent=2))


if __name__ == "__main__":
    main()
