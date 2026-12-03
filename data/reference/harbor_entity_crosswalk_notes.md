# harbor_entity_crosswalk.csv: notes

Owners: T1.2 (20-harbor pilot, 2026-11-18); **T2.1 (full harbor universe, 2026-11-23)**. Hand-built: every row was typed from the sources below, and nothing is generated from raw data. Edit by hand and record changes to existing rows in the Corrections log below. The `sam_*` columns are filled by `harborfund.ingest.sam apply` (a documented script), not by hand.

## What it is

The crosswalk for the **whole harbor universe: 63 harbors**. That is the 58 harbors of the fishing-port access-gaps inventory (`data/processed/ports.csv`, zajoseph/fishing-port-access-gaps at commit `53778aeb5b6326a7aad0cae25091e0387c189525`, the same commit T1.2 used), plus 5 harbors added in T2.1 under the approved addition rule (`harbor_additions.csv` and its notes). Each harbor is linked to:
- the entities that own or operate it (and, where relevant, its parent government and tenants or terminal operators with harbor awards), and
- the federal recipient identifiers (UEI and legacy DUNS) those entities use, plus their SAM.gov registration status.

It has **81 rows**: 66 owner, 8 operator, 5 parent_government, 2 tenant_operator. Confidence: high 46, medium 18, low 17. Per the decisions log, this table is the only harbor↔entity link. Facilities of multi-facility owners, and which harbor each belongs to under the site rule, are in `harbor_facilities.csv`.

**54 of 63 harbors have at least one owner UEI.** The 9 without one are listed under "No UEI found" below; 8 of them are owned by special districts with no USAspending profile, which the SAM.gov script looks up by name.

## T2.1 method (2026-11-23)

- **Kept T1.2's 29 rows.** T1.3's problem list was checked. One change: the Long Beach Harbor Department row (see Corrections log). The County of Orange row stays without a UEI until the SAM.gov lookup runs.
- **38 new inventory harbors** (CA 20, OR 8, WA 10). Owners were taken from the inventory's harbor names and its `facilities.csv` operator column, then checked on owner or agency pages where the owner was not obvious (Shelter Cove, Port of Chinook, Port of Peninsula). Identifiers were looked up through the USAspending public API from a browser on usaspending.gov:
  - `POST /api/v2/recipient/` (keyword search) and `GET /api/v2/recipient/{id}/?year=all` (profile: UEI, DUNS, address, alternate names, totals);
  - `POST /api/v2/autocomplete/recipient/` for names the keyword search missed;
  - `POST /api/v2/search/spending_by_award/` with award keywords (e.g. "Port of San Francisco", "Marina del Rey") to find the registration a harbor's own awards went to.
- **Big governments** (cities, counties, City and County of SF) follow T1.2's rule: the harbor's own department registration if one exists (Port of SF at Pier 1), otherwise the city- or county-wide registration with `medium`, and the general registration as `parent_government` (`low`). Where no registration could be tied to the harbor beyond one award (County of LA for Marina del Rey; City of San Diego for Mission Bay), the row is `low`.
- **Tenants and terminal operators** (`tenant_operator`): only T1.1 recipients with awards for work at a harbor in the universe. AltaSea (Port of LA) and LBCT LLC (Long Beach). SSA Terminals (Seattle) was not given a row because its work is at Terminal 5, outside WA-seattle under the site rule. The Coquille Tribe's corporation (Mithihkwuh EDC) is the **operator** of the added Ko'Kwel Wharf.
- **Added harbors**: 5 rows of owners plus their operators/parents, after the user approved the addition rule (2026-11-23).
- **Checks** (by script, 2026-11-23): every inventory harbor_id has at least one row; every `county_fips` is in `coastal_counties.csv`; harbor names, states and counties match the inventory; no duplicate harbor × entity × role; every owner UEI in `harbor_facilities.csv` is in the crosswalk. `harborfund.link.crosswalk_match` still runs on the new table (pandas 3.0.5); 38 of 38 tests pass.

### Notes for T2.2 (matching against this table)
- **`tenant_operator` rows are not used by `crosswalk_match`'s four versions**, which filter on owner/operator/parent roles. T2.2 should add a version that includes them (T1.3 code not edited, per the kickoff).
- **Owners with more than one harbor share a UEI**, so their awards come back `flagged_multi`: Humboldt Bay Harbor District (CA-humboldt-bay, CA-shelter-cove), Port of Willapa Harbor (WA-bay-center, WA-tokeland), Port of Bellingham (WA-bellingham, WA-blaine). Resolve with place of performance and `harbor_facilities.csv`.
- **Rerunning T1.3's pilot scoring on this table changes its numbers.** `sample_counties()` takes the counties from the crosswalk, so the review universe grows from 241 to 403 awards. To reproduce T1.3, use the crosswalk at PR #9's merge commit (`f9e942f`).
- More T1.1 data issues found: the Port of Port Townsend FY2022 EDA record carries Port Angeles' Marine Trades Industrial Park description; `recipient_is_state_gov` is True for most port districts' PIDP awards (not only Newport).

## Pilot sample selection rule (T1.2; agreed with the user 2026-11-18 before research)

1. **Universe:** the 58 inventory harbors (CA 30, OR 12, WA 16), all inside the 42 NOAA coastal counties.
2. **Size:** about 20 harbors, roughly in proportion to state counts: **CA 10, OR 5, WA 5**.
3. **Owner type:** cover every type present in the inventory: port/harbor district, city (including city port departments), county, tribal, private/marina, and mixed public/private.
   - **State-agency gap:** no inventory harbor appeared to be owned by a state agency, and research found none. The sample therefore has no state-agency owner, and none was added from outside the inventory (user's decision).
   - The California State Lands Commission does show up as the underlying owner of leased sovereign land at Huntington Harbour. It gets no row, because awards would not go to it.
4. **Size of harbor:** include large cargo ports (San Diego Bay, LA/Long Beach, Seattle, Coos Bay/Charleston, Humboldt Bay) and small fishing harbors (e.g. Depoe Bay, Bay Center, La Push).
5. **Award overlap:** recipient names in T1.1's in-scope prime awards (`in_scope & in_fy_window`) and subawards were read before selection. The sample was then split between:
   - harbors whose owner appeared to have USAspending awards (11 expected), and
   - harbors whose owner appeared to have none (9 expected).
   T1.3 can then measure both matches and misses. After research, 10 harbors have at least one crosswalk UEI among T1.1's in-scope recipients (see the summary below). Seattle moved to "no" because only the Northwest Seaport Alliance, not the Port of Seattle, appears in T1.1.
6. **T1.1 hard cases are included:**
   - CA-humboldt-bay and WA-westport cover the Eureka award that carries Port of Grays Harbor's UEI.
   - WA-la-conner, the inventory harbor nearest the Swinomish award, covers the Swinomish case.
7. **Deliberate traps:**
   - CA-santa-cruz: the City of Santa Cruz has awards, but the harbor belongs to an independent port district.
   - OR-charleston: another entity has an award in the same place.
   - WA-seattle: a joint-venture recipient.
   - CA-dana-point and CA-channel-islands: counties that register by department.

| harbor_id | State | Owner type (sample stratum) | Size | Picked because |
|---|---|---|---|---|
| CA-humboldt-bay | CA | mixed (harbor district + city) | large | Hard case: wrong UEI on the Eureka award; city and district both own facilities |
| CA-crescent-city | CA | harbor district | small | Small harbor that won PIDP |
| CA-trinidad | CA | tribal | small | Tribal owner; awards may not be harbor projects |
| CA-san-diego-bay | CA | port district | large | Large port, several UEIs |
| CA-los-angeles-long-beach | CA | city port departments | large | Awards go to city-named registrations |
| CA-morro-bay | CA | city | small | City harbor with no award |
| CA-santa-cruz | CA | port district | medium | Wrong-entity trap (City of Santa Cruz) |
| CA-channel-islands | CA | county | medium | County owner with no separate harbor registration |
| CA-dana-point | CA | county owner + private operator | medium | Public-private master lease |
| CA-huntington-harbour | CA | private/mixed | small | Private marinas |
| OR-newport | OR | port district | medium | Port with PIDP and EDA |
| OR-charleston | OR | port district | large | Coquille Tribe award in the same place |
| OR-winchester-bay | OR | county | small | County owner; marina division has its own no-UEI profile |
| OR-depoe-bay | OR | city | small | Very small city harbor |
| OR-warrenton | OR | city | small | City harbor; shares a PacFIN code with Astoria |
| WA-westport | WA | port district | medium | Other side of the Eureka UEI case |
| WA-la-conner | WA | port district | small | Nearest harbor to the Swinomish award |
| WA-la-push | WA | tribal | small | Tribal owner plus tribal enterprise operator |
| WA-seattle | WA | port district | large | Joint-venture recipient (NWSA) |
| WA-bay-center | WA | port district | small | Tiny port district with no award |

## Columns

| Column | Meaning |
|---|---|
| `harbor_id` | `port_id` from the port inventory, or an addition ID `<ST>-add-<slug>` (T2.1/T2.1b; rule in `harbor_additions_notes.md`). Every `harbor_id` is in `harbor_universe.csv` and vice versa (checked by `harborfund.reference.universe check`) |
| `harbor_name` | `port_name` from the port inventory, unchanged (for additions: `port_name` in `harbor_additions.csv`) |
| `state` | USPS code |
| `county_fips` | 5-digit county GEOID of the harbor's inventory county. All values are in `coastal_counties.csv`, and the county names match the inventory (checked by script, 2026-11-18) |
| `entity_name` | Entity name in plain form. The registered name can differ (e.g. "LOS ANGELES, CITY OF" for the Harbor Department); see `notes` |
| `entity_role` | `owner`: owns the harbor or its main public facilities, or holds the tidelands grant under them. `operator`: runs the harbor or marina under the owner (lessee, enterprise, county division). `parent_government`: the general government to which awards may go instead of the owning department (secondary in matching). `tenant_operator` (T2.1): a tenant or terminal operator that received a T1.1 award for work at the harbor; only T1.1 recipients are included |
| `entity_type` | `harbor_district`, `port_district`, `city`, `city_department`, `county`, `county_department`, `tribal_government`, `tribal_enterprise`, `private` |
| `uei` | UEI(s), primary first, separated by `;`. Empty = none found or none could be assigned (see `notes`) |
| `legacy_duns` | 9-digit DUNS, separated by `;`. Includes DUNS from DUNS-only profiles that have no UEI. Leading zeros kept (read as string) |
| `id_source` | `usaspending_recipient <profile URL>` for the primary profile; `other (…)` when no profile applies |
| `match_confidence` | Confidence that the listed identifiers belong to this entity's role at this harbor. `high`: single clear registration at the right address or with harbor alternate names. `medium`: the right government, but a government-wide registration, or a profile with no UEI. `low`: several candidate registrations and none clearly the harbor's, or unidentified private entities |
| `source_urls` | Sources for ownership and role, plus extra profile URLs; separated by ` ; ` |
| `unverified_fields` | Columns not confirmed by a primary source, separated by `;` |
| `notes` | Evidence, alternate IDs, same-name traps, and flags for T1.3/T2.2 |
| `sam_status` (T2.1) | SAM.gov registration status of the row's primary UEI: `active`, `expired`, other SAM status in lower case (e.g. `inactive`), or `none_found` (not returned by the default query nor by the expired re-check). Rows without a UEI: `none_found` if the SAM name lookup returned nothing, `name_candidates_review` if it returned candidates (pick by hand; never assign by name). `not_checked` until `harborfund.ingest.sam apply` has run |
| `sam_checked_date` (T2.1) | Date (UTC) of the SAM.gov response the status came from |
| `sam_source` (T2.1) | `SAM Entity API v3 <raw response file>`; statuses of secondary UEIs when they differ; or the name query used |

## How identifiers were found

- **Source:** USAspending public API, 2026-11-18, run from a browser on usaspending.gov:
  - `POST /api/v2/recipient/` (keyword search) and `GET /api/v2/recipient/{id}/?year=all` (profile: UEI, DUNS, address, alternate names, all-years totals);
  - `POST /api/v2/search/spending_by_award/` for the two hard-case awards.
- Profile URLs (`https://www.usaspending.gov/recipient/<id>/latest`) are recorded so every identifier can be rechecked.
- **SAM.gov was not used:** its pages render in JavaScript, as in T0.3. One case needs a SAM.gov entity search (County of Orange, CA; see open items).
- **Ownership** comes from owner or agency pages, State Lands Commission records, county releases, and the inventory's own names, listed per row in `source_urls`.
- **Legacy DUNS** is what USAspending shows on the profile. USAspending back-fills UEIs onto old awards, so a DUNS-only profile (no UEI) usually means pre-2022 awards that were never linked to a UEI. These DUNS are recorded so T1.3 can match older awards.

## Hard cases and how they were resolved

1. **Eureka award with Port of Grays Harbor's UEI** (T1.1 open issue).
   - Award 693JF72444090, $8,672,986, funds design and permitting for a heavy-lift offshore-wind terminal at the **Redwood Marine Terminal**, which the Humboldt Bay Harbor District owns.
   - The Port of Grays Harbor profile (KC4CLTVG4HR8) lists "HUMBOLDT BAY HARBOR RECREATION CONSERVATION DISTRICT" among its alternate names. The UEI was misapplied to Humboldt's award.
   - **Resolution:** the crosswalk keeps each UEI with its true owner. T1.3 should override this award to CA-humboldt-bay. A UEI-only match would put it at WA-westport.
2. **Swinomish FY2022-round PIDP** (award 693JF72344040, $11,073,627).
   - Funds a Swinomish Port Authority master plan, boat ramp, commercial-pier design and mooring float **on tribal lands**. The place of performance is coded WI54880 (Superior, WI).
   - It is not a La Conner Marina (Port of Skagit) project, so the Swinomish Indian Tribal Community (UEI M4EWJ7AWAD17) gets no row.
   - **Resolution:** recorded as a harbor missing from the inventory, for T2.1 to decide.
3. **Big cities register their port departments under the city name.**
   - Port of Los Angeles = "LOS ANGELES, CITY OF" (TYUJZWJ8N568, San Pedro address).
   - Port of Long Beach = "CITY OF LONG BEACH" (DBSHZ2LVFAE6, 415 W Ocean Blvd).
   - **Resolution:** chosen by registration address and harbor alternate names. General-city UEIs are recorded as `parent_government` with `low` confidence, because each city has many department UEIs.
4. **Counties registering by department.**
   - County of Ventura: no Harbor Department registration found, so the county-wide UEI is given (`medium`).
   - County of Orange, CA: **no UEI assigned**. None of 8+ CA registrations is the harbor's. Candidates are listed in `notes`.
5. **Operators with USAspending profiles but no UEI or DUNS:** Dana Point Harbor Partners, Salmon Harbor Marina, Quileute Tribal Enterprises. Recorded as "No UEI found" with the profile URL.
6. **Same-name recipients in other states.** Every match must use UEI, never name alone:
   - City of Eureka (SD, KS, IL); City of Long Beach (WA, NY, MS); City of Trinidad (CO); City of Warrenton (MO); County of Douglas (12 other states); County of Orange (NY, VA, TX, IN).
7. **Bad alternate names in recipient profiles**, a data-quality signal:
   - Trinidad Rancheria → "CHEROKEE NATION"
   - Quileute → "LAC DU FLAMBEAU BAND…"
   - Port of LA → "TOWN OF STONINGTON"
   - Port of Grays Harbor → "MIAMI-DADE COUNTY"

## No UEI found (kept, not dropped)

| harbor_id | Entity | Where searched |
|---|---|---|
| CA-dana-point | County of Orange (OC Community Resources / Dana Point Harbor) | USAspending recipients "County of Orange", "Orange County", "Dana Point Harbor": 8+ CA department UEIs, none the harbor's |
| CA-dana-point | Dana Point Harbor Partners, LLC | USAspending recipient "Dana Point Harbor Partners": profile without UEI/DUNS |
| CA-huntington-harbour | Private marina lessees | USAspending recipients "PG Marina Investors", "Peters Landing", "Huntington Harbour": none |
| OR-winchester-bay | Salmon Harbor Marina | USAspending recipient "Salmon Harbor": profile without UEI/DUNS |
| WA-la-push | Quileute Tribal Enterprises | USAspending recipient "Quileute Tribal Enterprises": profile without UEI/DUNS |

Every harbor has at least one entity with a UEI, except **CA-dana-point** (19 of 20).

T2.1 additions (searched 2026-11-23 with recipient keyword search, recipient autocomplete and award-keyword search; all queued for a SAM.gov name lookup):

| harbor_id | Entity | Where searched |
|---|---|---|
| CA-noyo-harbor | Noyo Harbor District | Recipients "Noyo", "Noyo Harbor District", "Harbor District"; autocomplete; awards "Noyo Harbor" (only USACE contractors and Caltrans) |
| CA-pillar-point | San Mateo County Harbor District | Recipients "San Mateo County Harbor", "Mateo Harbor", "Mateo Co"; autocomplete; awards "San Mateo County Harbor District", "Pillar Point Harbor" |
| CA-moss-landing | Moss Landing Harbor District | Recipients "Moss Landing", "Moss Landing Harbor", "Landing Harbor"; autocomplete; awards "Moss Landing Harbor (District)" (USACE contractors only) |
| CA-port-san-luis | Port San Luis Harbor District | Recipients "Port San Luis", "San Luis Harbor", "Luis Harbor"; autocomplete; awards "Port San Luis (Harbor District)" |
| CA-oceanside | Oceanside Small Craft Harbor District | Recipients "Oceanside Small Craft", "Small Craft Harbor"; awards "Oceanside Small Craft Harbor", "Oceanside Harbor" |
| CA-shelter-cove | Shelter Cove Fishing Preservation, Inc. | Recipients "Shelter Cove" (23 unrelated businesses) |
| OR-florence | Port of Siuslaw | Profile exists without UEI/DUNS; awards "Port of Siuslaw" (two 2008 ODOT awards) |
| WA-chinook | Port of Chinook | Recipients "Chinook", "Port of Chinook", "Chinook Port"; autocomplete; awards "Port of Chinook" |
| WA-nahcotta | Port of Peninsula | Recipients "Peninsula", "Port of Peninsula", "Peninsula Port", "Port of Pen"; autocomplete; awards "Port of Peninsula" |

Harbors with no owner UEI after T2.1: **9 of 63** (CA-dana-point plus the eight district harbors above other than Shelter Cove, whose owner is the Humboldt Bay district).

### T2.1b resolution (2026-11-29)

SAM.gov name lookups (run by the user, 2026-11-24 to 11-29) gave one candidate for six districts and 10 of 82 records for County of Orange. Each pick was checked against the owner's or an agency's published address and the SAM entity type, shown to the user, and approved before it was written (Corrections log). A name hit alone set nothing.

| harbor_id | UEI written | Confidence | Check |
|---|---|---|---|
| CA-pillar-point | GHDGG36YDFM1 | high | 504 Avenue Alhambra, El Granada = district transparency page; U.S. Local Government |
| CA-port-san-luis | PJP1DVFMLEM7 | high | 3950 Avila Beach Dr = district site; Port Authority; registered 2026-04-30 |
| OR-florence | UYNWCTLHHM49 | high | 100 Harbor St = port contact page and Oregon Blue Book; Port Authority |
| CA-moss-landing | D3XHBCB5N5E6 | high | 7881 Sandholdt Rd = Monterey County and State Lands pages; SAM type "U.S. State Government" (likely a self-entry error) |
| CA-noyo-harbor | KFQ4JZBJTC75 | medium | 19101 S Harbor Dr = CA DBW listing; SAM type "Other Not For Profit Organization" (unexplained) |
| WA-chinook | NGANKD2WT1J6 | medium | 743 Water St = WPPA directory; port website unreachable |
| CA-dana-point | NSL7YHK1TQP8 | medium | County-wide COUNTY OF ORANGE registration (Santa Ana), not a harbor or OC Parks registration; the County owns the harbor. Pages 2–9 of the name query are queued (`EXTRA_NAME_PAGES`) to look for a department registration |

**Still without an owner UEI (2 of 68 after T2.2 part 2):**
- CA-oceanside: the Oceanside Small Craft Harbor District returned 0 SAM hits under both name forms ("Oceanside Small Craft Harbor District", "Oceanside Harbor District"). It is a dependent district governed by the City Council (SD LAFCO 2024), and the City of Oceanside row (`parent_government`, Q7GAM2JK79C1, active) stays the matching fallback.
- WA-nahcotta: Port of Peninsula returned 0 SAM hits under all three name forms ("Port of Peninsula", "Peninsula Port of", "Port District of Peninsula").
- The five tribal harbors added in T2.1b got owner UEIs from USAspending profiles in T2.2 part 1 (user-approved 2026-12-01; Corrections log).

### SAM follow-up results (applied in T2.2 part 2, 2026-12-03, user-approved)
Raw responses in data/raw/sam/2026-12-01/ and 2026-12-02/ (manifest rows); `sam apply` had already filled the `sam_*` columns on `main`. Picks were shown to the user before anything was written. A name hit alone set nothing.
- **UEI batch for the 7 UEIs written in T2.2 part 1** (req_d4e4664f01d6466d.json, req_c245eec5997fd61c.json): the 5 primaries are active and their SAM physical addresses match the rows (Tulalip 6406 Marine Dr; Lummi 2665 Kwina Rd; Suquamish 18490 Suquamish Way NE; Port Gamble S'Klallam 31912 Little Boston Rd NE; Squaxin 10 SE Squaxin Ln). The secondaries RNJKCK7FHSM3 (Tulalip) and DYZHNMZAU637 (Squaxin) are `none_found` in the default and the expired (`registrationStatus=E`) checks; kept for matching older USAspending records, with a note.
- **Tribal name lookups:** 4 of the 5 tribes ran (Tulalip, Lummi, Suquamish, two name forms each). Port Gamble S'Klallam and Squaxin were never requested (no manifest rows); dropped, because the UEI batch already confirms their registrations. Tulalip and Suquamish returned only the UEIs already entered. Lummi returned TP4UB9N6TSA5 (entered), RUBHMLAX18Q4 (Sewer & Water District; stays out, user's choice 2026-12-01), PFBWGUKRTKE8 Lummi Nation Housing Authority and SBP9Z3D6M763 Lummi Nation Construction Co LLC (inactive). The last two are separate entities, not harbor owners: not entered. `apply` writes name-query results only for rows without a UEI, so these lookups are not in sam_name_queries.csv; they were read from the raw JSON.
- **Oceanside and Port of Peninsula variants:** 0 records each (above).
- **County of Orange, all pages (0–8):** 83 records, 80 unique UEIs, 15 of them County of Orange registrations (County Executive Office, Sheriff-Coroner x2, OC Community Services, OC Housing & Community Development, Environmental Health, OC Watersheds (inactive), Public Defender (inactive), Probation (inactive), Children and Families Commission (inactive), HIV Planning (inactive), TNYKC5J8PZK7 at 3160 Airway Ave, Costa Mesa = John Wayne Airport, NSL7YHK1TQP8 at 300 N Flower St, and two Superior Court registrations). None is a harbor, OC Parks, OC Community Resources or OC Dana Point Harbor registration. CA-dana-point keeps NSL7YHK1TQP8 (`medium`), which is government-wide under the UEI scope rule.

## Minutes per harbor

### T2.1 (38 inventory harbors + 5 additions)
- **Agent time (wall clock, kept separate from a person's):** the 38 inventory harbors took about 20 minutes, from the first batched recipient search (about 18:03 PT) to the last profile check (about 18:22 PT). That is about **0.5 minutes per harbor**, with 20–50 lookups per browser call. Writing the rows, the facilities table and the additions table took about 15 minutes more.
- **Person estimate (not timed; my estimate of doing the same steps by hand on usaspending.gov):**
  - port/harbor district with one registration (about 20 harbors): **5 min** each;
  - city or county owner with several registrations (about 11): **15 min** each;
  - district with no USAspending profile (8): **10 min** each to rule out, plus the SAM lookup;
  - added harbor (5, incl. evidence for the rule): **20–30 min** each.

  About **7–8 person-hours** for T2.1's crosswalk rows, excluding the facilities table (about 1–2 hours) and the SAM run.

### T1.2 (20 pilot harbors)

- **Wall clock:** about 22 minutes from staging T1.1's tables (10:48 ET) to the finished CSV (about 11:10 ET), for 20 harbors. That is roughly 1 minute per harbor.
- This includes batched API lookups (many harbors per call) and about 15 web searches to confirm ownership. It excludes sample selection and the coastal-county check.
- **Caution:** this is the pace of an agent batching API calls, not of a person. Time went mostly to the hard cases: big cities, department-registered counties, private or mixed harbors, and the two T1.1 awards. Port and harbor districts with one registration took seconds.
- **For T2.1:** expect about 1–2 minutes per simple district harbor and 5–15 minutes per mixed, county or private harbor, done the same way. The remaining 38 harbors are mostly WA/OR port districts, so a T2.1 crosswalk is a single-session task. Verifying the "low" rows in SAM.gov will need the user to run API calls on the Mac.

## Open items

- **SAM.gov follow-up run (T2.1b, user): done** (run 2026-11-30 to 12-02, committed 2026-12-03); results applied in T2.2 part 2 (section "SAM follow-up results" above).
- **SAM run of 2026-11-24/29 (verified in T2.1b):** `apply` reproduces this table exactly from the raw responses, and all 67 rows with a UEI match an independent parse of them. Two UEIs are `none_found` even with the `registrationStatus=E` re-check: Port of Port Angeles' second UEI GF62KEMC76M3 (no address in USAspending either) and City of Oakland's WZN1MD35H235 (the CA-add-oakland parent row; its second UEI F1MFYMVMF2N7 is inactive). Inactive owners: City of Trinidad (YWQTYF661H18, expired 2023-03-11) and City of Depoe Bay (WMKGYA583HK1, expired 2022-11-04). CA-huntington-harbour's "private marina lessees" row is the only original row still `not_checked`: it has no UEI and no name to search.
- Port of Newport: T1.1 has an EDA Public Works award under K5ZVUGL5VE53, but the profile's all-years total shows only the PIDP amount. Not resolved.
- Ownership for the port-district harbors (Crescent City, San Diego, Newport, Charleston, Westport) rests on the inventory names and recipient profiles. No separate ownership page was opened for them.
- **T2.1 ownership checks: done in T2.1b.** Redondo Beach, Newport Beach, Vallejo, Berkeley, Monterey, Point Arena, Blaine, Moss Landing and Oceanside were confirmed on owner or government pages, and `entity_role` (and Oceanside's `entity_name`) was removed from `unverified_fields` (Corrections log). Newport Beach: the City is trustee of most Newport Harbor tidelands, but some are administered by the County of Orange.
- **Coordinates:** now in `harbor_universe.csv`. Swinomish and the five T2.1b tribal harbors are still blank (no primary-source point found).
- **Quinault Tribal Enterprises / RPMM LLC** (a Westport marina and moorage business, 2014): inside WA-westport. A `tenant_operator` row is for T2.2 to consider if it has harbor awards.

## Corrections log

| Date | Row | Column | Old | New | Source |
| --- | --- | --- | --- | --- | --- |
| 2026-11-23 | CA-los-angeles-long-beach / City of Long Beach Harbor Department (DBSHZ2LVFAE6) | `match_confidence` | high | medium | T1.3 truth set rows 40–41: this UEI also carries City of Long Beach flood-control and CARES Act loan-fund awards |
| 2026-11-23 | same row | `notes` | (T1.2 text) | T1.2 text + "CORRECTION (T2.1, 2026-11-23): …" sentence on the City's non-port awards | T1.3 handoff, open issues |
| 2026-11-23 | all 29 T1.2 rows | new columns `sam_status`, `sam_checked_date`, `sam_source` | (none) | `not_checked`, blank, blank | T2.1 kickoff (column addition, not a value change) |
| 2026-11-29 | CA-pillar-point / San Mateo County Harbor District | `uei` | (blank) | GHDGG36YDFM1 | SAM name candidate data/raw/sam/2026-11-25/req_429c278370a83eaa.json; https://smharbor.com/transparency.html |
| 2026-11-29 | same row | `match_confidence`; `sam_status` | low; name_candidates_review | high; active | address and entity-type check (T2.1b handoff) |
| 2026-11-29 | CA-port-san-luis / Port San Luis Harbor District | `uei` | (blank) | PJP1DVFMLEM7 | SAM name candidate data/raw/sam/2026-11-25/req_2eb4e442a1aa8778.json; https://portsanluis.com/2259/Pay-My-Bill |
| 2026-11-29 | same row | `match_confidence`; `sam_status` | low; name_candidates_review | high; active | address and entity-type check (T2.1b handoff) |
| 2026-11-29 | OR-florence / Port of Siuslaw | `uei` | (blank) | UYNWCTLHHM49 | SAM name candidate data/raw/sam/2026-11-25/req_a9b37b0b58347537.json; https://portofsiuslaw.com/contact-us ; https://sos.oregon.gov/blue-book/government/Pages/other-ports.aspx |
| 2026-11-29 | same row | `match_confidence`; `sam_status` | medium; name_candidates_review | high; active | address and entity-type check (T2.1b handoff) |
| 2026-11-29 | CA-moss-landing / Moss Landing Harbor District | `uei` | (blank) | D3XHBCB5N5E6 | SAM name candidate data/raw/sam/2026-11-25/req_5607ede0496d1550.json; https://countyofmonterey.gov/government/departments-a-h/elections/candidates/harbor ; https://www.slc.ca.gov/granted-public-trust-lands/grantees/moss-landing-harbor-district/ |
| 2026-11-29 | same row | `match_confidence`; `sam_status` | low; name_candidates_review | high; active | address and entity-type check (T2.1b handoff) |
| 2026-11-29 | CA-noyo-harbor / Noyo Harbor District | `uei` | (blank) | KFQ4JZBJTC75 | SAM name candidate data/raw/sam/2026-11-25/req_8c879e2061368744.json; https://dbw.parks.ca.gov/BoatingFacilities/f/41 |
| 2026-11-29 | same row | `match_confidence`; `sam_status` | low; name_candidates_review | medium; active | address and entity-type check (T2.1b handoff) |
| 2026-11-29 | WA-chinook / Port of Chinook | `uei` | (blank) | NGANKD2WT1J6 | SAM name candidate data/raw/sam/2026-11-25/req_d4828f663a3d88a5.json; https://www.washingtonports.org/business-directory/page/2/ |
| 2026-11-29 | same row | `match_confidence`; `sam_status` | low; name_candidates_review | medium; active | address and entity-type check (T2.1b handoff) |
| 2026-11-29 | CA-dana-point / County of Orange (OC Community Resources / Dana Point Harbor) | `uei` | (blank) | NSL7YHK1TQP8 | SAM name candidate data/raw/sam/2026-11-24/req_4b114c294a9d5c16.json; https://bos5.ocgov.com/sites/bos5.egovoc.com/files/2023-04/TownHallPresentation.pdf |
| 2026-11-29 | same row | `match_confidence`; `sam_status` | low; name_candidates_review | medium; active | address and entity-type check (T2.1b handoff) |
| 2026-11-29 | CA-redondo-beach / City of Redondo Beach | `unverified_fields` | entity_role | (blank) | https://www.slc.ca.gov/Meeting_Summaries/2004_Documents/10-06-04/Items/100604C20.pdf ; https://Redondo.org/departments/waterfront_and_economic_development/harbor/ |
| 2026-11-29 | CA-newport-beach / City of Newport Beach | `unverified_fields` | entity_role | (blank) | https://newportbeachca.gov/government/departments/harbor/resources/harbor-charges/commercial-tidelands-permits-and-leases/faqs ; https://ecms.newportbeachca.gov/Web/0/doc/2377644/Page1.aspx |
| 2026-11-29 | CA-vallejo / City of Vallejo | `unverified_fields` | uei;entity_role | uei | https://www.cityofvallejo.net//Userfiles/DBFiles/server_16925367/202108/17971973/city_of_vallejo_marina_newsletter_may_2020.pdf |
| 2026-11-29 | CA-berkeley / City of Berkeley | `unverified_fields` | entity_role | (blank) | https://berkeleyca.gov/your-government/about-us/departments/parks-recreation-waterfront ; https://berkeleyca.gov/sites/default/files/documents/2021-05-14%20Draft%20Infrastructure%20Assessment%20-%20Hargreaves%20Jones.pdf |
| 2026-11-29 | CA-monterey / City of Monterey | `unverified_fields` | uei;entity_role | uei | https://www.monterey.org/city_facilities/harbor___marina/visitors/fishermans_wharf_and_wharf_ii.php ; https://www.codepublishing.com/CA/Monterey/html/Monterey17.html |
| 2026-11-29 | CA-point-arena / City of Point Arena | `unverified_fields` | entity_role | (blank) | https://pointarena.ca.gov/government/departments/harbor-pier ; https://pointarena.ca.gov/?p=5063 |
| 2026-11-29 | WA-blaine / Port of Bellingham | `unverified_fields` | entity_role | (blank) | https://apps.ecology.wa.gov/gsp/Sitepage.aspx?csid=2205 ; https://portofbellingham.com/310/Harbor-Expansions |
| 2026-11-29 | CA-moss-landing / Moss Landing Harbor District | `unverified_fields` | legacy_duns;entity_role | legacy_duns | https://www.slc.ca.gov/granted-public-trust-lands/grantees/moss-landing-harbor-district/ |
| 2026-11-29 | CA-oceanside / Oceanside Small Craft Harbor District | `unverified_fields` | entity_name;entity_role;uei;legacy_duns | uei;legacy_duns | https://www.sdlafco.org/home/showpublisheddocument/8502/638774606402300000 ; https://oceanside3.prod-as.govaccess.org/home/showpublisheddocument/4040/637953037247530000 |
| 2026-11-29 | CA-oceanside / City of Oceanside | `unverified_fields` | entity_role | (blank) | https://www.sdlafco.org/home/showpublisheddocument/8502/638774606402300000 |
| 2026-11-29 | 5 new rows: WA-add-tulalip, WA-add-lummi, WA-add-suquamish, WA-add-port-gamble, WA-add-squaxin-arcadia (owner, tribal_government) | (row) | (none) | added, UEI blank, `sam_status` not_checked | harbor_additions.csv (T2.1b tribal screen, user-approved 2026-11-29) |
| 2026-12-01 | WA-add-tulalip / owner (tribal_government) | `uei`; `legacy_duns`; `id_source`; `match_confidence`; `unverified_fields` | (blank); (blank); not looked up; low; uei;legacy_duns | ELUVLMGA6RD1;RNJKCK7FHSM3; 040182198;603191870; USAspending profile; high; (blank) | USAspending recipient profile (https://www.usaspending.gov/recipient/c3af27ef-648c-485f-7e74-3484bd387e62-R, https://www.usaspending.gov/recipient/c4f263e2-471b-c2db-c39b-a1c31624e514-R); address check https://www.tulaliptribes-nsn.gov/Contact; **user-approved 2026-12-01** (T2.2 part 1) |
| 2026-12-01 | WA-add-lummi / owner (tribal_government) | `uei`; `legacy_duns`; `id_source`; `match_confidence`; `unverified_fields` | (blank); (blank); not looked up; low; uei;legacy_duns | TP4UB9N6TSA5; 020245247; USAspending profile; high; (blank) | USAspending recipient profile (https://www.usaspending.gov/recipient/00f96565-5a09-035a-81b3-4ca729d68162-R); address check https://goia.wa.gov/node/1520; **user-approved 2026-12-01** (T2.2 part 1) |
| 2026-12-01 | WA-add-suquamish / owner (tribal_government) | `uei`; `legacy_duns`; `id_source`; `match_confidence`; `unverified_fields` | (blank); (blank); not looked up; low; uei;legacy_duns | DJYSH2AJVUX5; 085807071; USAspending profile; high; (blank) | USAspending recipient profile (https://www.usaspending.gov/recipient/77820bbe-04d6-4bb2-4639-de058387a7c5-R); address check https://www.kitsapeda.org/about/investors/investor-directory/p/item/18400/the-suquamish-tribe; **user-approved 2026-12-01** (T2.2 part 1) |
| 2026-12-01 | WA-add-port-gamble / owner (tribal_government) | `uei`; `legacy_duns`; `id_source`; `match_confidence`; `unverified_fields` | (blank); (blank); not looked up; low; uei;legacy_duns | F198VLW2KAA9; 060038890; USAspending profile; high; (blank) | USAspending recipient profile (https://www.usaspending.gov/recipient/c9f8aa01-c5cb-8c47-3f18-9968f886cd11-R); address check https://goia.wa.gov/node/1519; **user-approved 2026-12-01** (T2.2 part 1) |
| 2026-12-01 | WA-add-squaxin-arcadia / owner (tribal_government) | `uei`; `legacy_duns`; `id_source`; `match_confidence`; `unverified_fields` | (blank); (blank); not looked up; low; uei;legacy_duns | Z7LUCA1NAJ85;DYZHNMZAU637; 606460475;171880883; USAspending profile; high; (blank) | USAspending recipient profile (https://www.usaspending.gov/recipient/8497e5d9-31ba-c653-4577-efed6d657feb-P, https://www.usaspending.gov/recipient/acaf3874-9e79-7061-69e6-dfd91237f784-R); address check https://goia.wa.gov/node/1519; **user-approved 2026-12-01** (T2.2 part 1) |
| 2026-12-03 | WA-add-tulalip, -lummi, -suquamish, -port-gamble, -squaxin-arcadia / owner (tribal_government) | `notes` | "SAM status not_checked until the user's SAM follow-up run (applied in T2.2 part 2)." | SAM follow-up result (primary active, address matches); Tulalip and Squaxin secondaries noted as having no SAM registration; Lummi's two other name hits noted as not entered | data/raw/sam/2026-12-02/req_d4e4664f01d6466d.json, req_c245eec5997fd61c.json; data/raw/sam/2026-12-01/req_fb56b5f2020efd4e.json, req_eaf0e3b837abce38.json; **user-approved 2026-12-03** (T2.2 part 2) |
| 2026-12-03 | CA-dana-point / County of Orange (owner) | `notes` | "Only 10 of 82 SAM name results were fetched; the rest may hold a department registration." | all 83 records fetched; no harbor registration; UEI kept, government-wide | data/raw/sam/2026-11-24/req_4b114c294a9d5c16.json and data/raw/sam/2026-12-02/ (8 pages); John Wayne Airport address https://files.ocair.com/annualreport/2024/web/conclusion.html; **user-approved 2026-12-03** (T2.2 part 2) |
