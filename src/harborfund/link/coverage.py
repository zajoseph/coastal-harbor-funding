"""T2.2 part 1 coverage check: candidate awards per harbor, automatic matching only.

No hand review happens here (Gate 1's review is part 2). For every harbor in
data/reference/harbor_universe.csv and every competitive program, this module
counts **candidate** awards of four kinds (an award can be a candidate for more
than one harbor):

- ``entity_pass``: ID match (UEI, then legacy DUNS) to an owner / operator /
  tenant_operator row with a **harbor-specific** UEI, location check agrees
  (harbor county = recipient or place-of-performance county).
- ``entity_fail``: the same ID match, location check disagrees.
- ``govwide``: ID match through a **government-wide** UEI (county-, city- or
  tribal-government-wide registration on an owner/operator row) or a
  ``parent_government`` row, location check agrees. Every award to those
  governments passes the location check, so these are reported separately.
- ``kw_only``: harbor keyword flag, located in the harbor's county, no entity
  match to any harbor.

Coverage measures (T2.2 kickoff):

- **broad**: any candidate of any kind;
- **strict**: ``entity_pass`` **and** the harbor keyword flag (T1.3: 75% precision).

Subawards: exact duplicate FFATA reports are dropped; a pass-through subaward is
dropped when its prime is a candidate for the same harbor (settled 2026-11-22).
BRIC/PDM come from OpenFEMA subapplications (accepted/selected only), not state primes.

    uv run python -m harborfund.link.coverage    # -> data/processed/coverage_check/
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from harborfund import config
from harborfund.ingest import usaspending as us
from harborfund.link import crosswalk_match as cm

UNIVERSE_PATH = config.REFERENCE_DIR / "harbor_universe.csv"
USASPENDING_DIR = config.PROCESSED_DIR / "usaspending_competitive"
SUBAPP_PATH = config.PROCESSED_DIR / "bric_pacific_subapplicants.csv"
OUT_DIR = config.PROCESSED_DIR / "coverage_check"

ALL_ROLES = {"owner", "operator", "parent_government", "tenant_operator"}
# crosswalk_match gains a version with tenant_operator rows (T2.1 handoff item).
cm.VERSIONS.setdefault("all_roles", {"roles": ALL_ROLES, "drop_low": False})

# --- UEI scope ----------------------------------------------------------------
HARBOR_SPECIFIC_TYPES = {
    "port_district",
    "harbor_district",
    "city_department",
    "county_department",
    "tribal_enterprise",
    "private",
}
GOVWIDE_TYPES = {"city", "county", "tribal_government"}
# Row-level exceptions, keyed by UEI (documented in docs/coverage_check.md).
UEI_SCOPE_OVERRIDES = {
    # City of Long Beach Harbor Department registration also carries City
    # flood-control and CARES loan-fund awards (T1.3 truth set rows 40-41).
    "DBSHZ2LVFAE6": "government_wide",
}

# Programs: competitive inventory rows; Sea Grant pulled but out of totals; PSGP robustness.
EXCLUDED_FROM_TOTALS = {"sea_grant"}
ROBUSTNESS_ONLY = {"fema_psgp"}

PERIODS = [("pre-IIJA", 0, 2021), ("IIJA", 2022, 2024), ("rollback", 2025, 2026)]


def period(fy: pd.Series) -> pd.Series:
    out = pd.Series(pd.NA, index=fy.index, dtype="string")
    for name, lo, hi in PERIODS:
        out[fy.between(lo, hi)] = name
    return out


def uei_scope(cw: pd.DataFrame) -> pd.Series:
    """'harbor_specific' | 'government_wide' | 'parent' for each crosswalk row."""
    s = pd.Series("harbor_specific", index=cw.index, dtype="string")
    s[cw["entity_type"].isin(GOVWIDE_TYPES)] = "government_wide"
    s[cw["entity_role"] == "parent_government"] = "parent"
    for uei, scope in UEI_SCOPE_OVERRIDES.items():
        s[cw["uei"].str.split(";").map(lambda xs, u=uei: u in xs)] = scope
    return s


def govwide_rows(cw: pd.DataFrame) -> pd.DataFrame:
    """Crosswalk rows whose UEI is government-wide or parent (for the report)."""
    x = cw.assign(uei_scope=uei_scope(cw))
    x = x[(x["uei_scope"] != "harbor_specific") & (x["uei"] != "")]
    cols = ["harbor_id", "entity_name", "entity_role", "entity_type", "uei"]
    return x[cols + ["match_confidence", "uei_scope", "notes"]]


# --- Award universe -----------------------------------------------------------


def _b(s: pd.Series) -> pd.Series:
    return cm._bool(s)


def usaspending_universe(primes: pd.DataFrame, subs: pd.DataFrame) -> pd.DataFrame:
    """In-scope coastal-county primes (FY window) and subawards, common shape.

    State-level primes (BRIC/BIG state recipients without a county) are left out:
    they can't be located at a harbor; their subawards and agency lists carry them.
    """
    p = primes[
        _b(primes["in_scope"]) & _b(primes["in_fy_window"]) & _b(primes["in_coastal_county"])
    ]
    s = subs[_b(subs["in_scope"])]
    dup = cm.flag_duplicate_subaward_reports(s)
    u = pd.concat([cm.unify_primes(p), cm.unify_subawards(s[~dup])], ignore_index=True)
    u.attrs["dropped_duplicate_subaward_reports"] = int(dup.sum())
    return u


# OpenFEMA HmaSubapplications ``status`` values treated as awarded (checked against
# the 2026-11-18 extract, T2.2 chat 2). The extract has no withdrawn / cancelled /
# de-obligated status and no negative obligation. ``selectionStatus`` is not used:
# it is blank for every PDM row, and "Identified for Further Review" also sits on
# BRIC rows still "Submitted to FEMA" (FY2023-25, not awarded).
AWARDED_STATUSES = {
    "Subaward Accepted",
    "Obligated",
    "Closed",
    "Closeout Initiated",
    "Subgrant Financial Reconciliation",
}
SUBAPP_PROGRAMS = {"bric", "pdm_competitive"}  # pdm_cpf earmarks -> T2.4; LPDM out of window


def _obligated(sa: pd.DataFrame) -> pd.Series:
    col = (
        "totalObligatedAmount_nominal"
        if "totalObligatedAmount_nominal" in sa
        else "totalObligatedAmount"
    )
    return pd.to_numeric(sa[col], errors="coerce").fillna(0.0)


def subapplicant_award_flag(sa: pd.DataFrame) -> pd.Series:
    """True where the subapplication is an award: awarded status and obligation > 0.

    ``Closed`` rows with $0 obligated (closed without funding) are not awards.
    """
    return sa["status"].isin(AWARDED_STATUSES) & (_obligated(sa) > 0)


def status_table(sa: pd.DataFrame) -> pd.DataFrame:
    """status x selectionStatus x program with counts, obligations and the award flag."""
    x = sa.assign(
        selectionStatus=sa["selectionStatus"].fillna("(blank)"),
        obligated=_obligated(sa),
        awarded=subapplicant_award_flag(sa),
    )
    x = x[pd.to_numeric(x["fiscalYear"], errors="coerce") >= config.STUDY_FY_START]
    return (
        x.groupby(["program_id", "status", "selectionStatus"])
        .agg(
            n=("obligated", "size"),
            n_obligated_pos=("obligated", lambda s: int((s > 0).sum())),
            obligated_nominal=("obligated", "sum"),
            n_awarded=("awarded", "sum"),
        )
        .reset_index()
    )


def subapplicant_awards(sa: pd.DataFrame, counties: set[str]) -> pd.DataFrame:
    """OpenFEMA BRIC/PDM-competitive subapplications that became awards, coastal counties, FY2010+."""
    fy = pd.to_numeric(sa["fiscalYear"], errors="coerce")
    keep = (
        (fy >= config.STUDY_FY_START)
        & sa["program_id"].isin(SUBAPP_PROGRAMS)
        & subapplicant_award_flag(sa)
    )
    sa = sa[keep]
    u = cm.subapplicant_universe(sa, counties)
    amt = _obligated(sa)
    amt.index = sa["subapplicationIdentifier"].values
    u["amount_nominal"] = amt.reindex(u["award_id"]).values
    # Keyword flag on the subapplication title (inventory rule for bric/pdm_competitive);
    # crosswalk_match leaves it False because T1.3 hand-labelled subapplicants instead.
    inv = us.load_inventory()
    for pid in u["program_id"].unique():
        m = u["program_id"] == pid
        rx = us.harbor_regex(inv, pid)
        if rx is None:
            u.loc[m, "harbor_kw_flag"] = True
        elif rx:
            u.loc[m, "harbor_kw_flag"] = us.text_flag(
                u.loc[m, "description"].fillna("").astype(str), us.whole_words(rx)
            )
    u["harbor_kw_flag"] = u["harbor_kw_flag"].astype(bool)
    return u


# --- Candidates ---------------------------------------------------------------


def candidate_pairs(awards: pd.DataFrame, cw: pd.DataFrame, universe: pd.DataFrame) -> pd.DataFrame:
    """One row per (award, harbor, kind). Kinds: entity_pass, entity_fail, govwide, kw_only."""
    cw = cw.reset_index(drop=True).copy()
    cw["uei_scope"] = uei_scope(cw)
    ids = cm.crosswalk_ids(cw, "all_roles").merge(
        cw[["uei_scope"]], left_on="cw_row", right_index=True
    )
    awards = awards.reset_index(drop=True).copy()
    awards["award_row"] = awards.index

    # ID match: UEI first, DUNS only where the UEI found nothing.
    by_uei = awards.merge(
        ids[ids["id_type"] == "uei"], left_on="uei", right_on="id_value", how="inner"
    )
    no_uei = ~awards["award_row"].isin(by_uei["award_row"])
    by_duns = awards[no_uei].merge(
        ids[ids["id_type"] == "duns"], left_on="duns", right_on="id_value", how="inner"
    )
    hits = pd.concat([by_uei, by_duns], ignore_index=True)
    if len(hits):
        hits["geo"] = [cm.geo_check(r, r["state"], r["county_fips"]) for _, r in hits.iterrows()]
        hits["kind"] = "entity_fail"
        ok = hits["geo"] == "agree"
        hits.loc[ok & (hits["uei_scope"] == "harbor_specific"), "kind"] = "entity_pass"
        hits.loc[ok & (hits["uei_scope"] != "harbor_specific"), "kind"] = "govwide"
        # A govwide/parent ID that fails location stays entity_fail (flagged, low value).
        hits = hits.sort_values("kind").drop_duplicates(["award_row", "harbor_id"])
    ent = (
        hits[["award_row", "harbor_id", "kind", "entity_role", "uei_scope", "id_type"]].copy()
        if len(hits)
        else pd.DataFrame(
            columns=["award_row", "harbor_id", "kind", "entity_role", "uei_scope", "id_type"]
        )
    )

    # Keyword-only: flagged, located in the harbor's county, no entity match anywhere.
    matched = set(ent["award_row"])
    kw = awards[awards["harbor_kw_flag"] & ~awards["award_row"].isin(matched)]
    h = universe[["harbor_id", "county_fips"]]
    kw_pairs = []
    for _, a in kw.iterrows():
        cs = cm._county_set(a["recipient_county"]) | cm._county_set(a["pop_county"])
        for hid in h.loc[h["county_fips"].isin(cs), "harbor_id"]:
            kw_pairs.append({"award_row": a["award_row"], "harbor_id": hid, "kind": "kw_only"})
    pairs = pd.concat([ent, pd.DataFrame(kw_pairs)], ignore_index=True)
    out = pairs.merge(awards, on="award_row", how="left")

    # Pass-through subawards whose prime is a candidate for the same harbor.
    prime_keys = set(
        zip(
            out.loc[out["award_source"] == "prime", "award_id"],
            out.loc[out["award_source"] == "prime", "harbor_id"],
        )
    )
    in_prime = pd.Series(
        [(p, h) in prime_keys for p, h in zip(out["prime_award_id"], out["harbor_id"])],
        index=out.index,
        dtype=bool,
    )
    pt = (out["award_source"] == "subaward") & in_prime
    out["passthrough_dropped"] = pt
    out = out[~out["passthrough_dropped"]].copy()
    out["strict"] = (out["kind"] == "entity_pass") & out["harbor_kw_flag"]
    out["period"] = period(out["fy"].astype("Int64"))
    return out


def harbor_table(
    pairs: pd.DataFrame, universe: pd.DataFrame, group: list[str] | None = None
) -> pd.DataFrame:
    """Counts and nominal dollars per harbor (x group) for each kind, plus broad/strict."""
    group = group or []
    keys = ["harbor_id", *group]
    p = pairs.copy()
    p["usd"] = p["amount_nominal"].fillna(0)
    wide = p.pivot_table(
        index=keys, columns="kind", values="usd", aggfunc=["size", "sum"], fill_value=0
    )
    wide.columns = [f"{k}_{'n' if a == 'size' else 'usd'}" for a, k in wide.columns]
    st = p[p["strict"]].groupby(keys).agg(strict_n=("award_id", "size"), strict_usd=("usd", "sum"))
    br = p.groupby(keys).agg(broad_n=("award_id", "nunique"), broad_usd=("usd", "sum"))
    t = wide.join(br, how="outer").join(st, how="outer").fillna(0).reset_index()
    base = (
        universe[["harbor_id", "core", "state", "owner_type"]]
        if "owner_type" in universe
        else universe[["harbor_id", "core", "state"]]
    )
    if group:
        return t.merge(base, on="harbor_id", how="left")
    return base.merge(t, on="harbor_id", how="left").fillna(0)


def share_with_candidate(ht: pd.DataFrame, by: list[str] | None = None) -> pd.DataFrame:
    """Share of harbors with >=1 broad / strict candidate, core and added separately."""
    by = by or []
    g = ht.assign(any_broad=ht["broad_n"] > 0, any_strict=ht.get("strict_n", 0) > 0)
    return (
        g.groupby(["core", *by])
        .agg(
            harbors=("harbor_id", "nunique"),
            broad=("any_broad", "mean"),
            strict=("any_strict", "mean"),
        )
        .reset_index()
    )


# --- Main ---------------------------------------------------------------------


def load_universe() -> pd.DataFrame:
    u = pd.read_csv(UNIVERSE_PATH, dtype=str, keep_default_na=False)
    u["core"] = u["core"].str.lower() == "true"
    return u


def run(out_dir: Path | None = None) -> dict:
    out_dir = out_dir or OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    uni = load_universe()
    cw = cm.load_crosswalk()
    primes = pd.read_csv(USASPENDING_DIR / "prime_awards.csv", dtype=str, low_memory=False)
    subs = pd.read_csv(USASPENDING_DIR / "subawards.csv", dtype=str, low_memory=False)
    aw = usaspending_universe(primes, subs)
    # BRIC/PDM: agency list replaces 97.047 primes/subawards (settled decision).
    aw = aw[
        ~aw["program_id"].isin(["bric", "pdm_competitive", "pdm_cpf", "pdm_other", "other_97047"])
    ]
    if SUBAPP_PATH.exists():
        sa = pd.read_csv(SUBAPP_PATH, dtype=str, low_memory=False)
        counties = set(uni["county_fips"])
        aw = pd.concat([aw, subapplicant_awards(sa, counties)], ignore_index=True)
    pairs = candidate_pairs(aw, cw, uni)
    pairs.to_csv(out_dir / "candidate_pairs.csv", index=False)
    govwide_rows(cw).to_csv(out_dir / "govwide_crosswalk_rows.csv", index=False)
    main = pairs[~pairs["program_id"].isin(EXCLUDED_FROM_TOTALS | ROBUSTNESS_ONLY)]
    ht = harbor_table(main, uni)
    ht.to_csv(out_dir / "harbor_coverage.csv", index=False)
    summary = {
        "awards_in_universe": len(aw),
        "pairs": len(pairs),
        "by_kind": pairs["kind"].value_counts().to_dict(),
        "share_core": share_with_candidate(ht).to_dict("records"),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    return summary


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    print(json.dumps(run(args.out_dir), indent=2, default=str))


if __name__ == "__main__":
    main()
