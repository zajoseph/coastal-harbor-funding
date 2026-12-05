# fws_big_facilities.csv: notes

One row per Pacific (CA, OR, WA) FWS Boating Infrastructure Grant (BIG) award. Rows come from FWS's own USAspending award descriptions (T2.2 part 1), from FWS Tier 2 lists, and, since T2.2c (2026-12-05), from the FWS yearly BIG funding lists FY2010–21.

## Columns
- `award_id`: FWS grant number (USAspending FAIN) or, for an award on an FWS list with no USAspending 15.622 prime, `FWS-T2-<list FY>-<state>-<facility>`.
- `fy`: the fiscal year used in the panel. **FY rule (T2.2c):** an FWS list labelled "FY N" is the BIG round funded from FY N apportionments (applications due in September of FY N−1; awards announced February–April of FY N), so its awards get `fy = N`. Evidence: the FY2010 Tier I RFA (applications due 2009-09-25, awards "by February 2010"); the FY2011 Tier 2 RFA (due 2010-09-22) and FY2011 awards announced 2011-03-14; WA RCO's "2010" BIG list labels Anacortes "Grant awarded (fiscal year 2011)". Where no FY2010–21 list names an award, `fy` stays the USAspending first-obligation year.
- `fy_basis`: `fws_list` or `usaspending_obligation`. `fws_list_fy`: the list year. `fy_usaspending`: the USAspending year as built in T2.2 part 1 (blank for FWS-only rows).
- `fws_amount_nominal`: federal amount on the FWS list (Tier 2 requested/recommended amount as printed). `agency_lists` uses it only where USAspending has no positive obligation (`amount_basis` = `fws_list`).
- `tier`: 1 / 2 / 1;2 / "not stated". Filled from a list only where the list names the award; never inferred from amounts. Tier 1 lists FY2014–21 give state totals, not projects, so they can't fill a tier for a specific award.
- `harbor_id` / `harbor_basis`: site rule (facility name → harbor_facilities.csv / inventory harbor). `none` = not an inventory harbor; enters no harbor.

## Sources (T2.2c)
FWS yearly funding PDFs FY2011–21 (`data/raw/fws_big/2026-12-05/`, manifest `fws_big_list`; Wayback copies of wsfrprograms.fws.gov / fws.gov/wsfrprograms, read with the user's permission); FWS FY2010 Tier 2 release, 2010-04-16 (https://www.fws.gov/story/2010-04/interior-secretary-announces-12-million-major-boating-grants; web page, no PDF); CA DBW BIG summary Aug 2020; WA RCO BIG-Grants-2010 and -2020.

## Known gaps
- No FWS list names F10AP00796 (Avalon fuel pier, Tier 2) or F11AP01063 (Redondo Beach moorings, Tier 2); they may be pre-FY2010 rounds (the FY2009 release names two California projects without detail). `fy` kept from USAspending; whether they belong in the FY2010–26 window is open.
- F15AP00250 (Point Hudson): "recommended for partial funding"; the awarded amount isn't printed.
- Pillar Point FY2020: FWS $341,762 vs CA DBW $371,762 (not resolved; FWS used). Anacortes FY2011: FWS $1,476,193 vs WA RCO $1,447,532.
- F17AP00247 = San Pedro Public Market Docks rests on elimination (the only FY2017 California Tier 2 award); USAspending obligation $1,349,623 vs $1,500,000 listed.
