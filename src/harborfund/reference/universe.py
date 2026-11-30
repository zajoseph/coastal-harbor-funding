"""The harbor universe: one row per harbor, the list every later task reads (T2.1b).

``data/reference/harbor_universe.csv`` combines

- the **58 inventory harbors** (``source = inventory``, ``core = true``): names, counties and
  coordinates from the fishing-port access-gaps inventory, ``data/processed/ports.csv`` at a
  pinned commit of zajoseph/fishing-port-access-gaps (the core analysis universe; decisions
  log, 2026-11-23), and
- the **harbors added under the addition rule** (``source = addition``, ``core = false``):
  rows of ``harbor_additions.csv`` with ``decision = added`` and an ``<ST>-add-<slug>`` ID.

Code downstream should read this table and filter on ``core`` rather than hard-code IDs.

Build (needs a local copy of the inventory file at the pinned commit)::

    git -C ../fishing-port-access-gaps show <commit>:data/processed/ports.csv > /tmp/ports.csv
    uv run python -m harborfund.reference.universe build --inventory /tmp/ports.csv \\
        --commit <commit>

Check (no inventory needed; also run by tests/test_universe.py)::

    uv run python -m harborfund.reference.universe check

The check fails if any crosswalk ``harbor_id`` is missing from the universe or the other way
round, if IDs repeat, if ``core`` disagrees with the ``-add-`` convention, if a county is not
one of the 42 coastal counties, if a harbor's state or county differs from the crosswalk, or
if a coordinate is given without a source (or a source claims a point that isn't there).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from harborfund import config

UNIVERSE_PATH = config.REFERENCE_DIR / "harbor_universe.csv"
ADDITIONS_PATH = config.REFERENCE_DIR / "harbor_additions.csv"
CROSSWALK_PATH = config.REFERENCE_DIR / "harbor_entity_crosswalk.csv"
COUNTIES_PATH = config.REFERENCE_DIR / "coastal_counties.csv"
INVENTORY_REPO = "zajoseph/fishing-port-access-gaps"
INVENTORY_FILE = "data/processed/ports.csv"

COLUMNS = [
    "harbor_id",
    "harbor_name",
    "state",
    "county_fips",
    "latitude",
    "longitude",
    "source",
    "core",
    "inventory_commit",
    "coordinate_source",
    "notes",
]


def _read(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def county_fips_lookup(counties: pd.DataFrame) -> dict[tuple[str, str], str]:
    return {(r.state, r.county_name): r.county_fips for r in counties.itertuples()}


def build(
    inventory: pd.DataFrame,
    inventory_commit: str,
    additions: pd.DataFrame,
    counties: pd.DataFrame,
) -> pd.DataFrame:
    fips = county_fips_lookup(counties)
    rows = []
    for r in inventory.itertuples():
        approx = "approximate" in r.coord_source.lower()
        rows.append(
            {
                "harbor_id": r.port_id,
                "harbor_name": r.port_name,
                "state": r.state,
                "county_fips": fips[(r.state, r.county)],
                "latitude": r.lat,
                "longitude": r.lon,
                "source": "inventory",
                "core": "true",
                "inventory_commit": inventory_commit,
                "coordinate_source": f"inventory coord_source: {r.coord_source}",
                "notes": "Inventory point marked approximate by the inventory." if approx else "",
            }
        )
    for r in additions[additions["decision"] == "added"].itertuples():
        rows.append(
            {
                "harbor_id": r.port_id,
                "harbor_name": r.port_name,
                "state": r.state,
                "county_fips": r.county_fips,
                "latitude": r.lat,
                "longitude": r.lon,
                "source": "addition",
                "core": "false",
                "inventory_commit": "",
                "coordinate_source": r.coord_source,
                "notes": f"Added {r.decided_date} under the addition rule; evidence in "
                "harbor_additions.csv. Non-core: dollar totals and sensitivity runs only.",
            }
        )
    out = pd.DataFrame(rows, columns=COLUMNS)
    order = {"CA": 0, "OR": 1, "WA": 2}
    out = out.assign(_s=out["source"].map({"inventory": 0, "addition": 1}))
    out = out.assign(_st=out["state"].map(order))
    return out.sort_values(["_s", "_st", "harbor_id"]).drop(columns=["_s", "_st"])


def check(universe: pd.DataFrame, crosswalk: pd.DataFrame, counties: pd.DataFrame) -> list[str]:
    """Return a list of problems (empty = consistent)."""
    problems = []
    u_ids, c_ids = set(universe["harbor_id"]), set(crosswalk["harbor_id"])
    if dup := sorted(universe.loc[universe["harbor_id"].duplicated(), "harbor_id"]):
        problems.append(f"duplicate harbor_id in universe: {dup}")
    if miss := sorted(c_ids - u_ids):
        problems.append(f"crosswalk harbor_id not in universe: {miss}")
    if miss := sorted(u_ids - c_ids):
        problems.append(f"universe harbor_id not in crosswalk: {miss}")
    is_add = universe["harbor_id"].str.contains("-add-", regex=False)
    if bad := sorted(universe.loc[is_add != (universe["core"] == "false"), "harbor_id"]):
        problems.append(f"core flag disagrees with -add- ID: {bad}")
    if bad := sorted(universe.loc[is_add != (universe["source"] == "addition"), "harbor_id"]):
        problems.append(f"source disagrees with -add- ID: {bad}")
    if bad := sorted(set(universe["core"]) - {"true", "false"}):
        problems.append(f"core must be true/false, found {bad}")
    if bad := sorted(
        universe.loc[~universe["county_fips"].isin(counties["county_fips"]), "harbor_id"]
    ):
        problems.append(f"county not among the 42 coastal counties: {bad}")
    cw = crosswalk.drop_duplicates("harbor_id").set_index("harbor_id")
    for r in universe.itertuples():
        if r.harbor_id in cw.index:
            x = cw.loc[r.harbor_id]
            if (x["state"], x["county_fips"]) != (r.state, r.county_fips):
                problems.append(f"{r.harbor_id}: state/county differs from crosswalk")
            if x["harbor_name"] != r.harbor_name:
                problems.append(f"{r.harbor_id}: harbor_name differs from crosswalk")
        has_pt = bool(r.latitude) and bool(r.longitude)
        if bool(r.latitude) != bool(r.longitude):
            problems.append(f"{r.harbor_id}: only one of latitude/longitude")
        if has_pt and not r.coordinate_source:
            problems.append(f"{r.harbor_id}: coordinate without coordinate_source")
        if not has_pt and not r.coordinate_source.startswith("not recorded"):
            problems.append(f"{r.harbor_id}: blank coordinate must say 'not recorded: <why>'")
        if has_pt and not (32 <= float(r.latitude) <= 49.1 and -125 <= float(r.longitude) <= -117):
            problems.append(f"{r.harbor_id}: coordinate outside the Pacific Coast box")
    return problems


def check_against_inventory(universe: pd.DataFrame, inventory: pd.DataFrame) -> list[str]:
    """Inventory rows must copy names and coordinates from the inventory exactly."""
    problems = []
    inv = inventory.set_index("port_id")
    core = universe[universe["source"] == "inventory"]
    if set(core["harbor_id"]) != set(inv.index):
        problems.append("inventory rows differ from the inventory's port_id list")
    for r in core.itertuples():
        if r.harbor_id in inv.index:
            x = inv.loc[r.harbor_id]
            if (x["port_name"], x["lat"], x["lon"]) != (r.harbor_name, r.latitude, r.longitude):
                problems.append(f"{r.harbor_id}: name or coordinates differ from the inventory")
    return problems


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--inventory", type=Path, required=True, help=f"{INVENTORY_FILE} copy")
    b.add_argument("--commit", required=True, help=f"{INVENTORY_REPO} commit of that file")
    c = sub.add_parser("check")
    c.add_argument("--inventory", type=Path, help="optional: also compare with the inventory")
    args = ap.parse_args(argv)
    counties = _read(COUNTIES_PATH)
    if args.cmd == "build":
        inv = _read(args.inventory)
        uni = build(inv, args.commit, _read(ADDITIONS_PATH), counties)
        uni.to_csv(UNIVERSE_PATH, index=False)
        print(f"wrote {UNIVERSE_PATH} ({len(uni)} rows; core {int((uni.core == 'true').sum())})")
    uni = _read(UNIVERSE_PATH)
    problems = check(uni, _read(CROSSWALK_PATH), counties)
    if getattr(args, "inventory", None):
        problems += check_against_inventory(uni, _read(args.inventory))
    for p in problems:
        print("PROBLEM:", p)
    if problems:
        sys.exit(1)
    print(
        f"OK: {len(uni)} harbors ({int((uni.core == 'true').sum())} core), "
        "IDs match the crosswalk both ways."
    )


if __name__ == "__main__":
    main()
