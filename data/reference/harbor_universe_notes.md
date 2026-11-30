# harbor_universe.csv: notes

Owner: T2.1b (2026-11-29). **This is the harbor list every later task reads** (project plan, Conventions). Code takes this file as input and filters on `core`; it doesn't hard-code harbor IDs.

## What it is

One row per harbor, 68 rows:

| | CA | OR | WA | All |
|---|---|---|---|---|
| Inventory harbors (`core = true`) | 30 | 12 | 16 | **58** |
| Added harbors (`core = false`) | 1 | 1 | 8 | **10** |

- **Core analysis universe = the 58 inventory harbors** (user, 2026-11-23). The inventory (fishing-port access-gaps) was assembled without reference to awards.
- **Added harbors** (`<ST>-add-<slug>`) meet the addition rule in `harbor_additions_notes.md`. They enter dollar totals and sensitivity runs only, never the main H1–H4 models. Five of them (T2.1) surfaced because they won federal awards, so including them would select on the outcome. The five tribal harbors added in T2.1b came from a name screen of tribes, several of which appeared in T1.1's award recipients.

## Columns

| Column | Meaning |
|---|---|
| `harbor_id` | Inventory `port_id`, or `<ST>-add-<slug>` for added harbors. Same IDs as `harbor_entity_crosswalk.csv` (checked both ways) |
| `harbor_name` | Inventory `port_name`, or `port_name` from `harbor_additions.csv` |
| `state` | USPS code |
| `county_fips` | 5-digit county GEOID; always one of the 42 coastal counties in `coastal_counties.csv`. Inventory rows: the inventory's county name mapped through `coastal_counties.csv` |
| `latitude`, `longitude` | Decimal degrees (WGS84 assumed; the inventory doesn't state a datum). Blank when no primary-source point was found |
| `source` | `inventory` or `addition` |
| `core` | `true` for inventory harbors, `false` for added harbors |
| `inventory_commit` | Inventory rows: the zajoseph/fishing-port-access-gaps commit the row was copied from (`53778aeb5b6326a7aad0cae25091e0387c189525`, `data/processed/ports.csv`, the same commit T1.2 and T2.1 used). Blank for added harbors |
| `coordinate_source` | Inventory rows: the inventory's `coord_source`, copied. Added harbors: the source opened in T2.1b, or `not recorded: <why>` when blank |
| `notes` | Flags (approximate inventory point; added-harbor note) |

## Coordinates

- **Inventory harbors:** copied unchanged from the inventory, including its own sources. **24 of the 58 inventory points are marked approximate by the inventory** (placed by hand on the harbor or marina); `notes` flags them. T2.6 should treat them as harbor-level points, not facility points.
- **Added harbors:**
  - CA-add-oakland, WA-add-tacoma, WA-add-olympia: NGA World Port Index (Pub. 150, 19th ed., 2009), entries 16340, 17700 and 17660. These are port reference points with whole-minute precision (about 1.8 km).
  - OR-add-kokwel-wharf: the applicant's GPS for the wharf in its ConnectOregon application, hosted on ODOT's site.
  - WA-add-swinomish and the five T2.1b tribal harbors: **blank**. No primary-source point was found (the NMFS consultation and Ecology's CZM letter for Swinomish give none). Left blank rather than guessed.

## How it is built and checked

```
git -C ../fishing-port-access-gaps show 53778aeb5b6326a7aad0cae25091e0387c189525:data/processed/ports.csv > /tmp/ports.csv
uv run python -m harborfund.reference.universe build --inventory /tmp/ports.csv --commit 53778aeb5b6326a7aad0cae25091e0387c189525
uv run python -m harborfund.reference.universe check --inventory /tmp/ports.csv
```

`check` (also run by `tests/test_universe.py`, without the inventory) fails on:
- a crosswalk `harbor_id` missing from the universe, or the other way round;
- a repeated ID;
- `core` or `source` disagreeing with the `-add-` convention;
- a county outside the 42 coastal counties;
- state, county or name differing from the crosswalk;
- a coordinate without a source, a blank coordinate without a `not recorded:` reason, or a point outside the Pacific Coast box.

With `--inventory`, it also checks that the inventory rows copy the inventory's IDs, names and coordinates exactly. Result on 2026-11-29: **OK, 68 harbors (58 core)**.

**To add or change a harbor:** edit `harbor_additions.csv` (and the crosswalk), rebuild, run `check`. Never edit this file by hand without rebuilding: the build is the record of where each value came from.
