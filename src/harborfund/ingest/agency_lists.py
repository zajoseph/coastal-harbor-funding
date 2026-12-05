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

FWS list year -> federal fiscal year (T2.2c): an FWS list labelled "FY N" is the BIG
round funded from FY N apportionments (applications due in September of FY N-1, awards
announced in February-April of FY N), so its rows carry ``fy = N``. ``fy_basis`` says
where ``fy`` came from (``fws_list`` or, where no list names the award,
``usaspending_obligation``); the USAspending first-obligation year is kept in
``fy_usaspending``. Where USAspending has no positive obligation for an award, the FWS
list amount (``fws_amount_nominal``) is used and ``amount_basis`` says so.

NFWF National Coastal Resilience Fund (NCRF, T2.2c): ``data/reference/ncrf_awards.csv``,
hand-built from the yearly NFWF grant slates (Pacific: CA, OR, WA). NFWF grants carry no
UEI, so a row reaches a harbor only through ``harbor_id`` (site rule, by project site) or,
as a review candidate only, through ``owner_name_candidate`` (recipient name resembles a
crosswalk owner's name; never an automatic assignment). Output:
``data/processed/agency_lists/ncrf_awards.csv``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from harborfund import config
from harborfund.link import crosswalk_match as cm

BIG_FACILITIES = config.REFERENCE_DIR / "fws_big_facilities.csv"
NCRF_AWARDS = config.REFERENCE_DIR / "ncrf_awards.csv"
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
            u["amount_basis"] = "usaspending_subaward"
            rows.append(u)
            continue
        if not f.county_fips:
            continue  # inland, statewide or unlocated: not in the coverage universe
        amt = (
            pd.to_numeric(pr.at[f.award_id, "total_obligated_amount"], errors="coerce")
            if f.award_id in pr.index
            else pd.NA
        )
        basis = "usaspending_obligation"
        fws_amt = pd.to_numeric(getattr(f, "fws_amount_nominal", ""), errors="coerce")
        if (pd.isna(amt) or amt <= 0) and pd.notna(fws_amt) and fws_amt > 0:
            amt, basis = float(fws_amt), "fws_list"
        if pd.isna(amt):
            amt, basis = None, "missing"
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
                        "amount_basis": basis,
                    }
                ]
            )
        )
    out = pd.concat(rows, ignore_index=True)
    out["fy"] = pd.to_numeric(out["fy"], errors="coerce").astype("Int64")
    return out


def ncrf_awards(ncrf: pd.DataFrame) -> pd.DataFrame:
    """NCRF slate rows in the unified award shape (no UEI; see module docstring).

    ``harbor_id_assigned`` holds the site-rule assignment (``none`` = no harbor);
    ``ncrf_name_candidate`` holds crosswalk harbor IDs whose owner name resembles the
    recipient (review only). The harbor keyword flag is the inventory's NCRF regex on
    the project title.
    """
    from harborfund.ingest import usaspending as us

    rx = us.harbor_regex(us.load_inventory(), "ncrf")
    title = ncrf["project"].fillna("").astype(str)
    kw = us.text_flag(title, us.whole_words(rx)) if rx else pd.Series(False, index=ncrf.index)
    out = pd.DataFrame(
        {
            "award_id": ncrf["ncrf_id"],
            "award_source": "agency_list_ncrf",
            "program_id": "ncrf",
            "fy": pd.to_numeric(ncrf["fy"], errors="coerce").astype("Int64"),
            "amount_nominal": pd.to_numeric(ncrf["nfwf_amount_nominal"], errors="coerce"),
            "recipient_name": ncrf["recipient"],
            "uei": pd.NA,
            "duns": pd.NA,
            "recipient_state": ncrf["state"],
            "recipient_county": ncrf["county_fips"].replace("", pd.NA),
            "pop_state": ncrf["state"],
            "pop_county": ncrf["county_fips"].replace("", pd.NA),
            "pop_city": pd.NA,
            "description": ncrf["project"] + " | " + ncrf["location"].fillna(""),
            "harbor_kw_flag": kw.astype(bool).values,
            "earmark_candidate_year": False,
            "geo_match_basis": "project_site",
            "prime_award_id": pd.NA,
            "amount_incomplete": False,
            "harbor_id_assigned": ncrf["harbor_id"],
            "ncrf_name_candidate": ncrf["owner_name_candidate"].fillna(""),
        }
    )
    return out


def run(out_dir: Path | None = None) -> dict:
    out_dir = out_dir or OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    fac = pd.read_csv(BIG_FACILITIES, dtype=str, keep_default_na=False)
    primes = pd.read_csv(USASPENDING_DIR / "prime_awards.csv", dtype=str, low_memory=False)
    subs = pd.read_csv(USASPENDING_DIR / "subawards.csv", dtype=str, low_memory=False)
    big = big_awards(fac, primes, subs)
    big.to_csv(out_dir / "fws_big_awards.csv", index=False)
    ncrf_summary = None
    if NCRF_AWARDS.exists():
        ncrf_ref = pd.read_csv(NCRF_AWARDS, dtype=str, keep_default_na=False)
        ncrf = ncrf_awards(ncrf_ref)
        ncrf.to_csv(out_dir / "ncrf_awards.csv", index=False)
        ncrf_summary = {
            "rows": len(ncrf),
            "by_fy": {str(k): int(v) for k, v in ncrf["fy"].value_counts().sort_index().items()},
            "usd_by_fy": {
                str(k): float(v) for k, v in ncrf.groupby("fy")["amount_nominal"].sum().items()
            },
            "harbor_assigned": int((~ncrf["harbor_id_assigned"].isin(["none", ""])).sum()),
            "name_candidates": int((ncrf["ncrf_name_candidate"] != "").sum()),
            "harbor_kw_flag": int(ncrf["harbor_kw_flag"].sum()),
        }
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
        "amount_basis": big["amount_basis"].value_counts().to_dict()
        if "amount_basis" in big
        else {},
        "ncrf": ncrf_summary,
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
