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
- **strict**: ``entity_pass`` **and** the harbor keyword flag (T1.3: 75% precision);
- **strict (government-wide)**: ``govwide`` (government-wide or parent ID, location agrees)
  **and** the harbor keyword flag: Gate 1's rule for when parent matches enter review
  (PM review point, 2026-12-01).

Strict can only count harbors whose owner/operator/tenant has a harbor-specific UEI, so
shares are reported over that group and over all core harbors; zeros are broken down by
UEI scope (``harbor_uei_groups``).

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
AGENCY_DIR = config.PROCESSED_DIR / "agency_lists"
OUT_DIR = config.PROCESSED_DIR / "coverage_check"
LA_LB = {"CA-los-angeles-long-beach"}
# Programs whose USAspending rows are replaced by an agency list (settled 2026-11-17).
AGENCY_LIST_PROGRAMS = {"fws_big"}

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
EXCLUDED_FROM_TOTALS = {
    "sea_grant",
    # Not inventory programs: other OCM competitions under 11.473; BUILD/AMHP/Marine
    # Highway/other NOFOs under 20.823 (kept in candidate_pairs as evidence).
    "other_11473",
    "other_20823",
}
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
    kwf = out["harbor_kw_flag"].astype(bool)
    out["strict"] = (out["kind"] == "entity_pass") & kwf
    out["strict_govwide"] = (out["kind"] == "govwide") & kwf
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
    sg = (
        p[p["strict_govwide"]]
        .groupby(keys)
        .agg(strict_govwide_n=("award_id", "size"), strict_govwide_usd=("usd", "sum"))
        if "strict_govwide" in p
        else pd.DataFrame()
    )
    br = p.groupby(keys).agg(broad_n=("award_id", "nunique"), broad_usd=("usd", "sum"))
    t = wide.join(br, how="outer").join(st, how="outer")
    if len(sg.columns):
        t = t.join(sg, how="outer")
    t = t.fillna(0).reset_index()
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
    g = ht.assign(
        any_broad=ht["broad_n"] > 0,
        any_strict=ht.get("strict_n", 0) > 0,
        any_strict_govwide=ht.get("strict_govwide_n", 0) > 0,
    )
    return (
        g.groupby(["core", *by])
        .agg(
            harbors=("harbor_id", "nunique"),
            broad=("any_broad", "mean"),
            strict=("any_strict", "mean"),
            strict_govwide=("any_strict_govwide", "mean"),
        )
        .reset_index()
    )


def harbor_uei_groups(cw: pd.DataFrame, universe: pd.DataFrame) -> pd.DataFrame:
    """Per harbor: UEI scope group and owner type (for strict denominators and zeros).

    ``uei_group``: 'harbor_specific' if any owner/operator/tenant_operator row has a
    harbor-specific UEI; else 'government_wide_only' if it has a government-wide or
    parent UEI; else 'no_uei'.
    """
    x = cw.assign(uei_scope=uei_scope(cw))
    x = x[x["uei"].fillna("") != ""]
    hs = set(
        x.loc[
            (x["uei_scope"] == "harbor_specific")
            & x["entity_role"].isin(["owner", "operator", "tenant_operator"]),
            "harbor_id",
        ]
    )
    gw = set(x.loc[x["uei_scope"] != "harbor_specific", "harbor_id"])
    owner = (
        cw[cw["entity_role"] == "owner"]
        .groupby("harbor_id")["entity_type"]
        .agg(lambda s: ";".join(sorted(set(s))))
    )
    u = universe[["harbor_id", "core", "state"]].copy()
    u["uei_group"] = "no_uei"
    u.loc[u["harbor_id"].isin(gw), "uei_group"] = "government_wide_only"
    u.loc[u["harbor_id"].isin(hs), "uei_group"] = "harbor_specific"
    u["owner_type"] = u["harbor_id"].map(owner).fillna("(no owner row)")
    return u


def strict_by_group(ht: pd.DataFrame, groups: pd.DataFrame) -> pd.DataFrame:
    """Core harbors: share with >=1 strict / strict_govwide / broad candidate, over all
    core harbors and over core harbors with a harbor-specific UEI."""
    h = ht.drop(columns=[c for c in ("state", "owner_type") if c in ht]).merge(
        groups.drop(columns=["core"]), on="harbor_id", how="left"
    )
    h = h[h["core"]]
    out = []
    for label, sub in (
        ("all core", h),
        ("core with harbor-specific UEI", h[h["uei_group"] == "harbor_specific"]),
    ):
        out.append(
            {
                "denominator": label,
                "harbors": len(sub),
                "broad": float((sub["broad_n"] > 0).mean()) if len(sub) else 0.0,
                "strict": float((sub.get("strict_n", 0) > 0).mean()) if len(sub) else 0.0,
                "strict_govwide": float((sub.get("strict_govwide_n", 0) > 0).mean())
                if len(sub)
                else 0.0,
            }
        )
    return pd.DataFrame(out)


def zeros_table(ht: pd.DataFrame, groups: pd.DataFrame, measure: str = "broad") -> pd.DataFrame:
    """Core harbors with no candidate under ``measure``, by UEI scope, owner type, state."""
    h = ht.drop(columns=[c for c in ("state", "owner_type") if c in ht]).merge(
        groups.drop(columns=["core"]), on="harbor_id", how="left"
    )
    h = h[h["core"]].copy()
    h["zero"] = h[f"{measure}_n"] == 0
    return (
        h.groupby(["uei_group", "owner_type", "state"])
        .agg(harbors=("harbor_id", "size"), zero=("zero", "sum"))
        .reset_index()
    )


def concentration(ht: pd.DataFrame, measure: str = "broad", top: int = 5) -> pd.DataFrame:
    """Share of core nominal dollars at the top-``top`` harbors, with and without LA/LB."""
    h = ht[ht["core"]]
    col = f"{measure}_usd"
    out = []
    for label, sub in (("with LA/LB", h), ("without LA/LB", h[~h["harbor_id"].isin(LA_LB)])):
        tot = sub[col].clip(lower=0).sum()
        topv = sub[col].clip(lower=0).nlargest(top)
        out.append(
            {
                "set": label,
                "measure": measure,
                "total_usd": float(tot),
                f"top{top}_usd": float(topv.sum()),
                f"top{top}_share": float(topv.sum() / tot) if tot else 0.0,
                f"top{top}_harbors": ";".join(sub.loc[topv.index, "harbor_id"].tolist()),
            }
        )
    return pd.DataFrame(out)


def load_adjacency(path: Path | None = None) -> set[tuple[str, str]] | None:
    """Census county adjacency pairs, or None if the file isn't present."""
    if path is None:
        files = sorted((config.RAW_DIR / "census").glob("*/county_adjacency*.txt"))
        if not files:
            return None
        path = files[-1]
    a = pd.read_csv(path, sep="|", dtype=str, encoding="latin-1")
    a.columns = [c.strip().lower().replace(" ", "_") for c in a.columns]
    c1 = next(c for c in a.columns if c.startswith("county_geoid"))
    c2 = next(c for c in a.columns if c.startswith("neighbor_geoid"))
    return {(x, y) for x, y in zip(a[c1], a[c2]) if x != y}


def county_line_count(pairs: pd.DataFrame, universe: pd.DataFrame, adj) -> pd.DataFrame:
    """entity_fail candidates whose award county borders the harbor county (only reason)."""
    if adj is None:
        return pd.DataFrame([{"note": "county adjacency file not present; count pending"}])
    hc = dict(zip(universe["harbor_id"], universe["county_fips"]))
    f = pairs[pairs["kind"] == "entity_fail"].copy()

    def adjacent_only(r):
        cs = cm._county_set(r["recipient_county"]) | cm._county_set(r["pop_county"])
        h = hc.get(r["harbor_id"])
        return bool(cs) and h not in cs and any((h, c) in adj for c in cs)

    f["adjacent_county"] = [adjacent_only(r) for _, r in f.iterrows()]
    return (
        f.merge(universe[["harbor_id", "core"]], on="harbor_id", how="left")
        .groupby(["core"])
        .agg(entity_fail=("award_id", "size"), adjacent_only=("adjacent_county", "sum"))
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
    # FWS BIG: facility-located agency list replaces the 15.622 state primes/subawards.
    big_path = AGENCY_DIR / "fws_big_awards.csv"
    if big_path.exists():
        big = pd.read_csv(big_path, dtype=str, low_memory=False)
        big["fy"] = pd.to_numeric(big["fy"], errors="coerce").astype("Int64")
        big["amount_nominal"] = pd.to_numeric(big["amount_nominal"], errors="coerce")
        big["harbor_kw_flag"] = cm._bool(big["harbor_kw_flag"])
        aw = aw[~aw["program_id"].isin(AGENCY_LIST_PROGRAMS)]
        aw = pd.concat([aw, big[[c for c in big.columns if c in aw.columns]]], ignore_index=True)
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
    groups = harbor_uei_groups(cw, uni)
    groups.to_csv(out_dir / "harbor_uei_groups.csv", index=False)
    sbg = strict_by_group(ht, groups)
    sbg.to_csv(out_dir / "strict_by_group.csv", index=False)
    for m in ("broad", "strict", "strict_govwide"):
        zeros_table(ht, groups, m).to_csv(out_dir / f"zeros_{m}.csv", index=False)
    conc = pd.concat([concentration(ht, m) for m in ("broad", "strict")], ignore_index=True)
    conc.to_csv(out_dir / "concentration.csv", index=False)
    cl = county_line_count(pairs, uni, load_adjacency())
    cl.to_csv(out_dir / "county_line.csv", index=False)
    summary = {
        "awards_in_universe": len(aw),
        "pairs": len(pairs),
        "by_kind": pairs["kind"].value_counts().to_dict(),
        "share_core": share_with_candidate(ht).to_dict("records"),
        "strict_by_group": sbg.to_dict("records"),
        "concentration": conc.to_dict("records"),
        "county_line": cl.to_dict("records"),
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
