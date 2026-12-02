"""Tables for docs/coverage_check.md from one coverage run's outputs (no re-matching).

Reads data/processed/coverage_check/ (written by ``harborfund.link.coverage``) and the
reference tables, and prints Markdown tables. Every number comes from that run's
candidate_pairs.csv / harbor_uei_groups.csv / summary.json.

    uv run python -m harborfund.link.coverage_report > /tmp/coverage_tables.md
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from harborfund import config
from harborfund.link import coverage as cv

RUN_DIR = cv.OUT_DIR
MAIN_EXCLUDED = cv.EXCLUDED_FROM_TOTALS | cv.ROBUSTNESS_ONLY
REVIEW_MIN_PER_AWARD = 0.85  # T1.3, untimed estimate


def md(df: pd.DataFrame) -> str:
    """Minimal Markdown table (no tabulate dependency)."""
    cols = [str(c) for c in df.columns]
    rows = [["" if pd.isna(v) else str(v) for v in r] for r in df.itertuples(index=False)]
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def load(run_dir: Path = RUN_DIR) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    p = pd.read_csv(run_dir / "candidate_pairs.csv", dtype=str, low_memory=False)
    p["usd"] = pd.to_numeric(p["amount_nominal"], errors="coerce").fillna(0.0)
    for c in ("strict", "strict_govwide", "harbor_kw_flag"):
        p[c] = p[c] == "True"
    g = pd.read_csv(run_dir / "harbor_uei_groups.csv", dtype=str, keep_default_na=False)
    g["core"] = g["core"] == "True"
    p = p.merge(g[["harbor_id", "core"]], on="harbor_id", how="left")
    s = json.loads((run_dir / "summary.json").read_text())
    return p, g, s


def _measures(d: pd.DataFrame, ids: pd.Series) -> dict:
    d = d[d["harbor_id"].isin(ids)]
    return {
        "harbors": len(ids),
        "broad": d["harbor_id"].nunique(),
        "broad excl. keyword-only": d.loc[d["kind"] != "kw_only", "harbor_id"].nunique(),
        "strict": d.loc[d["strict"], "harbor_id"].nunique(),
        "strict (gov-wide)": d.loc[d["strict_govwide"], "harbor_id"].nunique(),
    }


def _fmt(df: pd.DataFrame, pct_of: str | None = "harbors") -> str:
    out = df.copy()
    if pct_of:
        for c in out.columns:
            if c in ("broad", "broad excl. keyword-only", "strict", "strict (gov-wide)"):
                out[c] = [f"{v} ({v / n:.0%})" if n else "0" for v, n in zip(out[c], out[pct_of])]
    return md(out)


def table_shares(p: pd.DataFrame, g: pd.DataFrame) -> str:
    m = p[~p["program_id"].isin(MAIN_EXCLUDED)]
    core = g[g["core"]]
    sets = [
        ("Core, all 58", core["harbor_id"]),
        (
            "Core with harbor-specific UEI",
            core.loc[core["uei_group"] == "harbor_specific", "harbor_id"],
        ),
        (
            "Core, government-wide UEI only",
            core.loc[core["uei_group"] == "government_wide_only", "harbor_id"],
        ),
        ("Core, no UEI", core.loc[core["uei_group"] == "no_uei", "harbor_id"]),
        ("Added (non-core)", g.loc[~g["core"], "harbor_id"]),
    ]
    return _fmt(pd.DataFrame([{"set": k, **_measures(m, v)} for k, v in sets]))


def table_by(p: pd.DataFrame, g: pd.DataFrame, col: str) -> str:
    m = p[~p["program_id"].isin(MAIN_EXCLUDED)]
    core_ids = g.loc[g["core"], "harbor_id"]
    rows = []
    for v, d in m.groupby(col):
        dc = d[d["harbor_id"].isin(core_ids)]
        rows.append(
            {
                col: v,
                **_measures(d, core_ids),
                "awards": dc["award_id"].nunique(),
                "candidate $ (pairs)": f"{dc['usd'].sum() / 1e6:,.1f}M",
            }
        )
    return _fmt(pd.DataFrame(rows))


def table_channel(p: pd.DataFrame, g: pd.DataFrame) -> str:
    m = p[~p["program_id"].isin(MAIN_EXCLUDED)]
    core_ids = g.loc[g["core"], "harbor_id"]
    ear = (m["program_id"] == "pidp") & (m["earmark_candidate_year"] == "True")
    rows = [
        {"channel": "competitive (all rows)", **_measures(m, core_ids)},
        {
            "channel": "competitive, excl. PIDP FY2024+ (CPF not yet split)",
            **_measures(m[~ear], core_ids),
        },
        {"channel": "PIDP FY2024+ only (competitive + CPF mixed)", **_measures(m[ear], core_ids)},
    ]
    return _fmt(pd.DataFrame(rows))


def table_zeros(run_dir: Path = RUN_DIR) -> str:
    z = pd.read_csv(run_dir / "zeros_by_dimension.csv", dtype=str, keep_default_na=False)
    z["zero/harbors"] = z["zero"] + "/" + z["harbors"]
    w = z.pivot_table(
        index=["dimension", "value"], columns="measure", values="zero/harbors", aggfunc="first"
    ).reset_index()
    order = {d: i for i, d in enumerate(cv.ZERO_DIMENSIONS)}
    w = w.sort_values(
        ["dimension", "value"], key=lambda s: s.map(order) if s.name == "dimension" else s
    )
    return md(w[["dimension", "value", "broad", "strict", "strict_govwide"]])


def zero_lists(run_dir: Path = RUN_DIR) -> str:
    z = pd.read_csv(run_dir / "zeros_by_dimension.csv", dtype=str, keep_default_na=False)
    z = z[z["dimension"] == "uei_group"]
    lines = []
    for m in ("broad", "strict", "strict_govwide"):
        for _, r in z[z["measure"] == m].iterrows():
            if r["zero_harbors"]:
                lines.append(
                    f"- **{m}, {r['value']}** ({r['zero']}): {r['zero_harbors'].replace(';', ', ')}"
                )
    return "\n".join(lines)


def table_review_queue(p: pd.DataFrame) -> str:
    # Gate 1: every entity match and keyword hit is reviewed; parent_government matches
    # enter only with a keyword hit or a harbor location (govwide kind = location agrees).
    drop = (
        (p["kind"] == "entity_fail")
        & (p["entity_role"] == "parent_government")
        & ~p["harbor_kw_flag"]
    )
    q = p[~drop]
    rows = []
    for lab, sel in (
        ("Programs in totals", ~q["program_id"].isin(MAIN_EXCLUDED)),
        ("PSGP (robustness only)", q["program_id"].isin(cv.ROBUSTNESS_ONLY)),
        (
            "Sea Grant, other_11473, other_20823 (not in totals)",
            q["program_id"].isin(cv.EXCLUDED_FROM_TOTALS),
        ),
    ):
        for scope, d in (("core", q[sel & q["core"]]), ("core + added", q[sel])):
            n = d["award_id"].nunique()
            rows.append(
                {
                    "programs": lab,
                    "harbors": scope,
                    "award-harbor pairs": len(d),
                    "unique awards": n,
                    "person-hours (unique awards x 0.85 min)": round(
                        n * REVIEW_MIN_PER_AWARD / 60, 1
                    ),
                    "person-hours (pairs)": round(len(d) * REVIEW_MIN_PER_AWARD / 60, 1),
                }
            )
    return md(pd.DataFrame(rows))


def table_concentration(run_dir: Path = RUN_DIR) -> str:
    c = pd.read_csv(run_dir / "concentration.csv")
    c["total"] = (c["total_usd"] / 1e6).map("{:,.1f}M".format)
    c["top-5"] = (c["top5_usd"] / 1e6).map("{:,.1f}M".format)
    c["top-5 share"] = c["top5_share"].map("{:.1%}".format)
    c["top-5 harbors"] = c["top5_harbors"].str.replace(";", ", ")
    return md(c[["measure", "set", "total", "top-5", "top-5 share", "top-5 harbors"]])


def table_big(p: pd.DataFrame) -> str:
    f = pd.read_csv(
        config.REFERENCE_DIR / "fws_big_facilities.csv", dtype=str, keep_default_na=False
    )
    b = p[(p["program_id"] == "fws_big") & p["core"]].merge(
        f[["award_id", "tier"]].rename(columns={"award_id": "prime_award_id"}),
        on="prime_award_id",
        how="left",
    )
    b["tier"] = b["tier"].replace("", "not stated").fillna("not stated")
    rows = []
    for t, d in b.groupby("tier"):
        rows.append(
            {
                "tier": t,
                "awards": d["award_id"].nunique(),
                "core harbors (broad)": d["harbor_id"].nunique(),
                "core harbors (entity match)": d.loc[d["kind"] != "kw_only", "harbor_id"].nunique(),
                "core harbors (strict)": d.loc[d["strict"], "harbor_id"].nunique(),
                "candidate $ (pairs)": f"{d['usd'].sum():,.0f}",
            }
        )
    return md(pd.DataFrame(rows))


def big_out_of_coverage() -> tuple[str, pd.DataFrame]:
    """The facility rows without a coastal county, split inland / statewide / unlocated."""
    f = pd.read_csv(
        config.REFERENCE_DIR / "fws_big_facilities.csv", dtype=str, keep_default_na=False
    )
    pa = pd.read_csv(cv.USASPENDING_DIR / "prime_awards.csv", dtype=str, low_memory=False)
    amt = (
        pa[pa["program_id"] == "fws_big"]
        .assign(v=lambda d: pd.to_numeric(d["total_obligated_nominal"], errors="coerce"))
        .groupby("award_id_fain")["v"]
        .sum()
    )
    out = f[f["county_fips"] == ""].copy()

    def cls(r) -> str:
        n = r["notes"].lower()
        if "inland" in n:
            return "inland"
        if r["facility"].startswith("(no description)") or "not identified" in n:
            return "unlocated"
        return "statewide / no single facility"

    out["class"] = out.apply(cls, axis=1)
    out["usd_nominal"] = out["award_id"].map(amt)
    s = (
        out.groupby("class")
        .agg(awards=("award_id", "size"), usd=("usd_nominal", "sum"))
        .reset_index()
    )
    s["usd"] = s["usd"].map("{:,.0f}".format)
    return md(s), out


def main() -> None:
    p, g, s = load()
    print("## Run record\n")
    print("```json\n" + json.dumps(s["run_record"], indent=1) + "\n```\n")
    print("## A1. Share of harbors with >=1 candidate\n")
    print(table_shares(p, g) + "\n")
    print("## A2. By channel (core)\n")
    print(table_channel(p, g) + "\n")
    print("## A3. By program (core)\n")
    print(table_by(p, g, "program_id") + "\n")
    print("## A4. By period (core)\n")
    print(table_by(p, g, "period") + "\n")
    print("## A5. Zeros (core): zero / harbors\n")
    print(table_zeros() + "\n")
    print("## A6. Zero harbors by UEI group\n")
    print(zero_lists() + "\n")
    print("## A7. Concentration (core, nominal $)\n")
    print(table_concentration() + "\n")
    print("## A8. Review queue (Gate 1 workflow)\n")
    print(table_review_queue(p) + "\n")
    print("## A9. FWS BIG candidates by tier (core)\n")
    print(table_big(p) + "\n")
    t, out = big_out_of_coverage()
    print("## A10. FWS BIG facility rows left out of coverage\n")
    print(t + "\n")
    print(md(out[["award_id", "fy", "tier", "state", "facility", "class", "usd_nominal"]]))


if __name__ == "__main__":
    main()
