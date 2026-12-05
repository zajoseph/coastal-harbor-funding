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
- ``big_facility``: an FWS BIG award whose facility was assigned to the harbor by name
  under the site rule (fws_big_facilities.csv, T2.2 part 2). Counted in broad, not strict.
  Where the subrecipient UEI matches the same harbor, the entity kind is kept instead.
- ``ncrf_site``: an NFWF NCRF grant whose project site was assigned to the harbor under the
  site rule (ncrf_awards.csv ``harbor_id``, T2.2c). Counted in broad, not strict.
- ``ncrf_name``: an NCRF grant whose recipient name resembles a crosswalk owner of the
  harbor (ncrf_awards.csv ``owner_name_candidate``). NFWF slates carry no UEI, so this is a
  **review candidate only**: in the review queue, **not** in broad or strict.

Coverage measures (T2.2 kickoff):

- **broad**: any candidate of any kind except ``ncrf_name``;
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
# Candidate kinds that enter the review queue but no coverage measure (T2.2c).
NOT_IN_BROAD = {"ncrf_name"}
# Kind given to a site-rule assignment, by program (default big_facility).
ASSIGNED_KIND = {"fws_big": "big_facility", "ncrf": "ncrf_site"}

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
    # Sonoma County Regional Parks: a department registration covering every county
    # park (its one profile award is a trail grant), not Spud Point Marina alone. With
    # it harbor-specific, CA-bodega-bay was counted in the harbor-specific UEI group
    # against the county = government-wide rule (T2.2 part 2, 2026-12-03).
    "LXKMK5ZYAYY7": "government_wide",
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
    # A USAspending subaward whose prime has an entity match belongs to that prime's
    # harbor (dropped there as a pass-through): it is not keyword-only anywhere else.
    # Bug found after coverage run 1 (2026-12-02): 30 subawards of entity-matched primes
    # (e.g. Port of Oakland and POLA Clean Ports subawards to terminal operators) became
    # kw_only candidates at every harbor in the subrecipient's county.
    is_prime = awards["award_source"] == "prime"
    matched_primes = set(awards.loc[is_prime & awards["award_row"].isin(matched), "award_id"])
    sub_of_matched = (awards["award_source"] == "subaward") & awards["prime_award_id"].isin(
        matched_primes
    )
    kw = awards[awards["harbor_kw_flag"] & ~awards["award_row"].isin(matched) & ~sub_of_matched]
    h = universe[["harbor_id", "county_fips"]]
    kw_pairs = []
    for _, a in kw.iterrows():
        cs = cm._county_set(a["recipient_county"]) | cm._county_set(a["pop_county"])
        for hid in h.loc[h["county_fips"].isin(cs), "harbor_id"]:
            kw_pairs.append({"award_row": a["award_row"], "harbor_id": hid, "kind": "kw_only"})
    pairs = pd.concat([ent, pd.DataFrame(kw_pairs)], ignore_index=True)

    # FWS BIG rows assigned to a harbor by facility name under the site rule
    # (fws_big_facilities.csv harbor_id, T2.2 part 2): the assignment replaces the
    # county-wide keyword pairs and any subrecipient-UEI match. "none" = no harbor.
    if "harbor_id_assigned" in awards:
        asg = awards[awards["harbor_id_assigned"].notna() & (awards["harbor_id_assigned"] != "")]
        want = {
            (r, hid)
            for r, v in zip(asg["award_row"], asg["harbor_id_assigned"])
            for hid in str(v).split(";")
            if hid not in ("none", "unlocated")
        }
        # Keep an entity pair (subrecipient UEI) only where it agrees with the assignment,
        # so strict keeps its meaning; drop county-wide keyword pairs of assigned rows.
        keyed = list(zip(pairs["award_row"], pairs["harbor_id"]))
        is_asg = pairs["award_row"].isin(asg["award_row"])
        agree = pd.Series([k in want for k in keyed], index=pairs.index, dtype=bool)
        keep = ~is_asg | (agree & (pairs["kind"] != "kw_only"))
        pairs = pairs[keep]
        have = set(zip(pairs["award_row"], pairs["harbor_id"]))
        prog = dict(zip(awards["award_row"], awards["program_id"]))
        big_pairs = [
            {
                "award_row": r,
                "harbor_id": h,
                "kind": ASSIGNED_KIND.get(prog.get(r), "big_facility"),
            }
            for r, h in sorted(want - have)
        ]
        pairs = pd.concat([pairs, pd.DataFrame(big_pairs)], ignore_index=True)
    # NCRF recipient-name candidates (review only; never an assignment, never in broad).
    if "ncrf_name_candidate" in awards:
        nc = awards[awards["ncrf_name_candidate"].fillna("") != ""]
        have = set(zip(pairs["award_row"], pairs["harbor_id"]))
        name_pairs = [
            {"award_row": r, "harbor_id": h, "kind": "ncrf_name"}
            for r, v in zip(nc["award_row"], nc["ncrf_name_candidate"])
            for h in str(v).split(";")
            if h and (r, h) not in have
        ]
        if name_pairs:
            pairs = pd.concat([pairs, pd.DataFrame(name_pairs)], ignore_index=True)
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


def review_queue(pairs: pd.DataFrame) -> pd.DataFrame:
    """Gate 1 hand-review queue: every candidate pair of a program in the totals.

    A ``parent_government`` match failing the location check without a keyword hit stays
    out (Gate 1); government-wide and parent matches that pass location are in, as in
    coverage run 3 (docs/coverage_check.md A8). BIG Tier 1 stays in (it stays in the data;
    flagged ``big_tier``) and PSGP, Sea Grant, ``other_11473`` and ``other_20823`` stay out.
    """
    drop = (
        (pairs["kind"] == "entity_fail")
        & (pairs["entity_role"] == "parent_government")
        & ~pairs["harbor_kw_flag"].astype(bool)
    )
    q = pairs[~drop & ~pairs["program_id"].isin(EXCLUDED_FROM_TOTALS | ROBUSTNESS_ONLY)].copy()
    q["match_type"] = q["kind"]
    return q.sort_values(["program_id", "harbor_id", "award_id"]).reset_index(drop=True)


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
    br = (
        p[~p["kind"].isin(NOT_IN_BROAD)]
        .groupby(keys)
        .agg(broad_n=("award_id", "nunique"), broad_usd=("usd", "sum"))
    )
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


ZERO_DIMENSIONS = ["uei_group", "owner_type", "state", "size_class"]


def zeros_by_dimension(ht: pd.DataFrame, groups: pd.DataFrame) -> pd.DataFrame:
    """Core harbors with zero candidates, one row per measure x dimension x value."""
    h = ht.drop(columns=[c for c in ("state", "owner_type") if c in ht]).merge(
        groups.drop(columns=["core"]), on="harbor_id", how="left"
    )
    h = h[h["core"]]
    rows = []
    for m in ("broad", "strict", "strict_govwide"):
        z = h[f"{m}_n"] == 0
        for d in [c for c in ZERO_DIMENSIONS if c in h]:
            for v, sub in h.groupby(d):
                rows.append(
                    {
                        "measure": m,
                        "dimension": d,
                        "value": v,
                        "harbors": len(sub),
                        "zero": int(z[sub.index].sum()),
                        "zero_harbors": ";".join(sorted(sub.loc[z[sub.index], "harbor_id"])),
                    }
                )
    return pd.DataFrame(rows)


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


# --- Size proxy ---------------------------------------------------------------
# The inventory's ports.csv (fishing-port-access-gaps @ 53778ae) has no numeric size
# column: CA rows carry "unit share x% of CA ex-vessel value" in free text and OR/WA rows
# none. The same commit's data/processed/port_month.csv has monthly ex-vessel value per
# harbor (CDFW MFDE / ODFW / PacFIN), keyed on the same port_id. Size proxy = mean annual
# ex-vessel value, calendar 2019-2024 (the window the CA shares use). Where the
# landing unit is shared by several harbors (PacFIN/ODFW groups, n_ports_in_unit > 1) the
# value is not harbor-level, so those harbors get class "shared unit" instead of a guess.
SIZE_INVENTORY_COMMIT = "53778aeb5b6326a7aad0cae25091e0387c189525"
SIZE_PATH = config.RAW_DIR / "inventory" / SIZE_INVENTORY_COMMIT[:7] / "port_month.csv"
SIZE_YEARS = (2019, 2024)


def size_proxy(path: Path | None = None) -> pd.DataFrame | None:
    """Per inventory harbor: mean annual ex-vessel value 2019-24 and size class.

    Classes: terciles (small / medium / large) over harbors whose landing unit is their
    own (``n_ports_in_unit == 1``); 'shared unit' otherwise; 'no all-species value'
    where the only rows are one species (WA: Dungeness crab, regional PacFIN units). Withheld months count as
    missing (sum of published months / 6 years), so withheld-heavy small ports read low.
    Returns None if the file isn't present.
    """
    path = path or SIZE_PATH
    if not Path(path).exists():
        return None
    p = pd.read_csv(path, dtype={"month": str, "port_id": str})
    all_ports = sorted(p["port_id"].unique())
    # WA rows are Dungeness crab only, in regional PacFIN units: no all-species value.
    p = p[p["species_scheme"].fillna("all") == "all"]
    yr = p["month"].str[:4].astype(int)
    p = p[yr.between(*SIZE_YEARS)]
    nyears = SIZE_YEARS[1] - SIZE_YEARS[0] + 1
    g = p.groupby("port_id").agg(
        landing_unit=("unit_id", "first"),
        n_ports_in_unit=("n_ports_in_unit", "max"),
        months_published=("value_usd", lambda s: int(s.notna().sum())),
        exvessel_usd_2019_24=("value_usd", "sum"),
    )
    g["exvessel_annual_usd"] = g["exvessel_usd_2019_24"] / nyears
    own = g["n_ports_in_unit"] == 1
    g["size_class"] = "shared unit"
    g.loc[own, "size_class"] = pd.qcut(
        g.loc[own, "exvessel_annual_usd"], 3, labels=["small", "medium", "large"]
    ).astype(str)
    g = g.reindex(all_ports)
    g["size_class"] = g["size_class"].fillna("no all-species value")
    g.index.name = "harbor_id"
    return g.reset_index()


# --- Main ---------------------------------------------------------------------


def load_universe() -> pd.DataFrame:
    u = pd.read_csv(UNIVERSE_PATH, dtype=str, keep_default_na=False)
    u["core"] = u["core"].str.lower() == "true"
    return u


def _sha256(path: Path) -> str:
    import hashlib

    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def recompute_unparsed_kw(aw: pd.DataFrame, primes: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Keyword flag for programs whose inventory rule the ingest could not parse.

    Bug found after coverage run 2 (2026-12-02): ``harbor_regex`` only read a
    parenthesised regex, so raise_build_tiger ("keyword regex: harbor|port|...") was
    processed as "no rule in inventory" and never flagged. ``harbor_regex`` is fixed;
    until ``process`` is re-run on the raw files, the flag is recomputed here on the
    award description for those programs (the ingest's text may hold more fields).
    """
    inv = us.load_inventory()
    rules = primes.groupby("program_id")["harbor_rule"].first()
    fixed = {}
    aw = aw.copy()
    for pid, rule in rules.items():
        if rule != "no rule in inventory":
            continue
        rx = us.harbor_regex(inv, pid)
        if not rx:
            continue
        m = aw["program_id"] == pid
        flag = us.text_flag(aw.loc[m, "description"].fillna("").astype(str), us.whole_words(rx))
        aw.loc[m, "harbor_kw_flag"] = flag
        fixed[pid] = {"rows": int(m.sum()), "flagged": int(flag.sum())}
    aw["harbor_kw_flag"] = aw["harbor_kw_flag"].astype(bool)
    return aw, fixed


def run_record() -> dict:
    """Commit, UTC timestamp, and sha256 / mtime / size of every input file."""
    import datetime as dt
    import subprocess

    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            cwd=config.REFERENCE_DIR,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            check=False,
            capture_output=True,
            text=True,
            cwd=config.REFERENCE_DIR,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        commit, dirty = "unknown", ""
    inputs = [
        UNIVERSE_PATH,
        config.REFERENCE_DIR / "harbor_entity_crosswalk.csv",
        USASPENDING_DIR / "prime_awards.csv",
        USASPENDING_DIR / "subawards.csv",
        AGENCY_DIR / "fws_big_awards.csv",
        AGENCY_DIR / "ncrf_awards.csv",
        config.REFERENCE_DIR / "fws_big_facilities.csv",
        config.REFERENCE_DIR / "ncrf_awards.csv",
        SUBAPP_PATH,
        SIZE_PATH,
        *sorted((config.RAW_DIR / "census").glob("*/county_adjacency*.txt")),
    ]
    files = []
    for f in inputs:
        f = Path(f)
        if f.exists():
            st = f.stat()
            files.append(
                {
                    "path": str(f.relative_to(config.DATA_DIR.parent)),
                    "sha256": _sha256(f),
                    "bytes": st.st_size,
                    "mtime_utc": dt.datetime.fromtimestamp(st.st_mtime, dt.UTC).isoformat(),
                }
            )
        else:
            files.append({"path": str(f), "missing": True})
    return {
        "commit": commit,
        "worktree_dirty": bool(dirty),
        "run_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "inputs": files,
    }


def run(out_dir: Path | None = None) -> dict:
    out_dir = out_dir or OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    uni = load_universe()
    cw = cm.load_crosswalk()
    primes = pd.read_csv(USASPENDING_DIR / "prime_awards.csv", dtype=str, low_memory=False)
    subs = pd.read_csv(USASPENDING_DIR / "subawards.csv", dtype=str, low_memory=False)
    aw = usaspending_universe(primes, subs)
    aw, kw_fixed = recompute_unparsed_kw(aw, primes)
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
        keep = [
            c for c in big.columns if c in aw.columns or c in ("harbor_id_assigned", "big_tier")
        ]
        aw = pd.concat([aw, big[keep]], ignore_index=True)
    # NFWF NCRF: hand-built slate table (no USAspending rows; T2.2c).
    ncrf_path = AGENCY_DIR / "ncrf_awards.csv"
    if ncrf_path.exists():
        nc = pd.read_csv(ncrf_path, dtype=str, keep_default_na=False)
        nc["fy"] = pd.to_numeric(nc["fy"], errors="coerce").astype("Int64")
        nc["amount_nominal"] = pd.to_numeric(nc["amount_nominal"], errors="coerce")
        nc["harbor_kw_flag"] = cm._bool(nc["harbor_kw_flag"])
        for c in ("recipient_county", "pop_county", "uei", "duns", "prime_award_id"):
            nc[c] = nc[c].replace("", pd.NA)
        aw = aw[aw["program_id"] != "ncrf"]
        keep = [
            c
            for c in nc.columns
            if c in aw.columns or c in ("harbor_id_assigned", "ncrf_name_candidate")
        ]
        aw = pd.concat([aw, nc[keep]], ignore_index=True)
    if SUBAPP_PATH.exists():
        sa = pd.read_csv(SUBAPP_PATH, dtype=str, low_memory=False)
        counties = set(uni["county_fips"])
        aw = pd.concat([aw, subapplicant_awards(sa, counties)], ignore_index=True)
    pairs = candidate_pairs(aw, cw, uni)
    core = dict(zip(uni["harbor_id"], uni["core"].astype(str).str.lower() == "true"))
    pairs["core"] = pairs["harbor_id"].map(core)
    pairs.to_csv(out_dir / "candidate_pairs.csv", index=False)
    queue = review_queue(pairs)
    queue.to_csv(out_dir / "review_queue.csv", index=False)
    govwide_rows(cw).to_csv(out_dir / "govwide_crosswalk_rows.csv", index=False)
    main = pairs[~pairs["program_id"].isin(EXCLUDED_FROM_TOTALS | ROBUSTNESS_ONLY)]
    ht = harbor_table(main, uni)
    ht.to_csv(out_dir / "harbor_coverage.csv", index=False)
    groups = harbor_uei_groups(cw, uni)
    size = size_proxy()
    if size is not None:
        groups = groups.merge(size, on="harbor_id", how="left")
        groups["size_class"] = groups["size_class"].fillna("no inventory row")
    else:
        groups["size_class"] = "size file missing"
    groups.to_csv(out_dir / "harbor_uei_groups.csv", index=False)
    sbg = strict_by_group(ht, groups)
    sbg.to_csv(out_dir / "strict_by_group.csv", index=False)
    for m in ("broad", "strict", "strict_govwide"):
        zeros_table(ht, groups, m).to_csv(out_dir / f"zeros_{m}.csv", index=False)
    zeros_by_dimension(ht, groups).to_csv(out_dir / "zeros_by_dimension.csv", index=False)
    conc = pd.concat([concentration(ht, m) for m in ("broad", "strict")], ignore_index=True)
    conc.to_csv(out_dir / "concentration.csv", index=False)
    cl = county_line_count(pairs, uni, load_adjacency())
    cl.to_csv(out_dir / "county_line.csv", index=False)
    summary = {
        "run_record": run_record(),
        "kw_flag_recomputed": kw_fixed,
        "awards_in_universe": len(aw),
        "pairs": len(pairs),
        "by_kind": pairs["kind"].value_counts().to_dict(),
        "review_queue": {
            "pairs_core_plus_added": len(queue),
            "awards_core_plus_added": int(queue["award_id"].nunique()),
            "pairs_core": int(queue["core"].sum()),
            "awards_core": int(queue.loc[queue["core"], "award_id"].nunique()),
        },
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
