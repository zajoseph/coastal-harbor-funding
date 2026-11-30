# harbor_additions.csv: notes

Owner: T2.1 (2026-11-23). Hand-built. Every candidate harbor considered for the universe is listed, including rejected and deferred ones, with the decision, reason and evidence. Edit by hand; record changes to decided rows in a Corrections log at the end of this file.

## Approved addition rule (user, 2026-11-23)

T2.1 proposed the rule in writing before anything was added. The user decided two points: **any public harbor** (not only fishing harbors), and **separate owners only**.

1. **What counts as a harbor:** an improved in-water facility (basin, marina, wharf/pier, dock, hoist or launch) in one of the 42 NOAA coastal counties (`coastal_counties.csv`). Its owner or operator must be a public, special-district or tribal entity. Use is not restricted: cargo, fishing and recreational harbors all qualify.
2. **Separate owners only:** a candidate is added only if its owner has **no inventory harbor**. An inventory owner's other facilities (e.g. Port of Grays Harbor Terminal 4, Port of Seattle Terminal 5) stay `none` in `harbor_facilities.csv`, as the site rule says. They are not new harbors.
3. **Site rule first:** a facility inside a bay or harbor complex the inventory names belongs to that harbor and is not an addition.
4. **Minimum evidence (both):**
   - (a) the facility and its location in a coastal county, from a primary or agency source;
   - (b) the owner or operator, from an owner, agency or government record.

   A federal award alone is not evidence of a facility.
5. **Outside the 42 counties:** flag to the user; never added by changing the county list. No candidate so far is outside.
6. **IDs:** `<ST>-add-<slug>` (e.g. `WA-add-swinomish`). No inventory `port_id` contains `-add-`, so the two can't collide.
7. **Inventory fields filled:** `port_id`, `port_name`, `state`, `county`, `lat`, `lon`, `coord_source`, `in_round1` (= `N`), `context_notes`. The port inventory repo is not edited.

## Candidate sources searched (kickoff scope)

- **Tribal ports:** Swinomish first, then the Coquille Ko'Kwel Wharf (a T1.1 PIDP recipient). Ten more tribes were screened by name only in T2.1 and decided in T2.1b (below).
- **Port or harbor entities among T1.1's in-scope recipients** (primes `in_scope & in_fy_window`, plus in-scope subawards; staged from the user's Mac, mtimes 1795014122562 / 1795014122677) that no inventory harbor maps to.
- **State-agency check.** No inventory harbor is state-owned (T1.2). T2.1 checked the state agencies that appear in the T1.1 data or own the underlying lands: CA State Lands Commission, CA State Parks/DBW, CDFW, WA DNR, Oregon State Marine Board and WSDOT. **No state-agency-owned harbor was found.** WSDOT's Washington State Ferries terminals meet the letter of the rule; they are deferred with a proposed reject, for the user to confirm. This was not a systematic search of state facility registers.

## Columns

| Column | Meaning |
|---|---|
| `candidate` | Candidate harbor or entity |
| `candidate_source` | `tribal`, `t1.1_recipient`, `state_agency_check`, `tribal_screen`, `facilities_review` |
| `decision` | `added`, `rejected`, `deferred` |
| `port_id` … `context_notes` | Inventory fields, filled for added harbors |
| `in_coastal_counties` | Whether the county is one of the 42 |
| `added_via_award` | `yes` if the candidate surfaced because it received a federal award (see the caution below) |
| `reason`, `evidence_urls` | Why, and where from |
| `decided_date` | Date of the decision |

## Result

- **Added in T2.1 (5):** WA-add-swinomish, OR-add-kokwel-wharf, CA-add-oakland, WA-add-tacoma, WA-add-olympia.
- **Added in T2.1b (5, user-approved 2026-11-29):** WA-add-tulalip (Tulalip Marina), WA-add-lummi (Fisherman's Cove/Gooseberry Point), WA-add-suquamish (community dock), WA-add-port-gamble (Point Julia boat ramps), WA-add-squaxin-arcadia (Arcadia Point boat ramp). The last two are launch-only; the rule counts launches, and the user confirmed this.
- **Rejected (20):** the 14 of T2.1 (Port of Shelton; Port of Seattle's Elliott Bay terminals and inventory owners' other terminals; NWSA as a harbor; SSA Terminals; AltaSeads Conservancy; Port Angeles Waterfront Center; Noyo Center for Marine Science; Mithihkwuh EDC; five state agencies), plus **WSDOT ferry terminals** (user, 2026-11-23: transit stations, not harbors serving vessel owners) and five tribes with no tribal in-water facility found (Quinault, Jamestown S'Klallam, Shoalwater Bay, Lower Elwha, Nisqually).
- **Deferred:** none.
- **Coordinates (T2.1b):** Oakland, Tacoma and Olympia from the NGA World Port Index (whole-minute precision); Ko'Kwel Wharf from the applicant's GPS in its ConnectOregon application. Swinomish and the five T2.1b tribal harbors are blank (no primary-source point found).
- Every added harbor is in `harbor_universe.csv` with `core = false`.

The T2.1b screen used the same rule and minimum evidence (owner or agency pages, tribal codes and resolutions, agency documents). As in T2.1, it covered only the candidates named in the kickoff: it was not a search of all tribal or public facilities under the rule.

## Caution: additions select on the outcome

All five added harbors surfaced because they won federal awards (`added_via_award = yes`). Harbors that never won an award can't surface through these sources. Adding only award winners therefore pushes up the share of harbors with awards, and biases H1 toward finding that capacity predicts awards. T3 should estimate with and without the added harbors (filter `harbor_id` containing `-add-`), or add harbors from a source independent of awards (e.g. a state public-port list) before T2.8.

## Corrections log

Changes to rows decided earlier (decision, ID or coordinates).

| Date | Row | Column | Old | New | Source |
| --- | --- | --- | --- | --- | --- |
| 2026-11-29 | Port of Oakland | `lat` | (blank) | 37.8167 | T2.1b |
| 2026-11-29 | Port of Oakland | `lon` | (blank) | -122.3333 | T2.1b |
| 2026-11-29 | Port of Oakland | `coord_source` | not recorded: no primary-source coordinate opened in T2.1 (fill before T2.6 needs it) | NGA World Port Index (Pub. 150, 19th ed., 2009), entry 16340, 37°49′N 122°20′W; whole-minute precision (about 1.8 km); https://apps.dtic.mil/sti/pdfs/ADA510220.pdf | T2.1b |
| 2026-11-29 | Port of Tacoma (and NWSA as operator) | `lat` | (blank) | 47.2833 | T2.1b |
| 2026-11-29 | Port of Tacoma (and NWSA as operator) | `lon` | (blank) | -122.4167 | T2.1b |
| 2026-11-29 | Port of Tacoma (and NWSA as operator) | `coord_source` | not recorded: no primary-source coordinate opened in T2.1 (fill before T2.6 needs it) | NGA World Port Index (Pub. 150, 19th ed., 2009), entry 17700, 47°17′N 122°25′W; whole-minute precision (about 1.8 km); https://apps.dtic.mil/sti/pdfs/ADA510220.pdf | T2.1b |
| 2026-11-29 | Port of Olympia | `lat` | (blank) | 47.0500 | T2.1b |
| 2026-11-29 | Port of Olympia | `lon` | (blank) | -122.9000 | T2.1b |
| 2026-11-29 | Port of Olympia | `coord_source` | not recorded: no primary-source coordinate opened in T2.1 (fill before T2.6 needs it) | NGA World Port Index (Pub. 150, 19th ed., 2009), entry 17660, 47°03′N 122°54′W; whole-minute precision (about 1.8 km); https://apps.dtic.mil/sti/pdfs/ADA510220.pdf | T2.1b |
| 2026-11-29 | Ko'Kwel Wharf (Coquille Indian Tribe) | `lat` | (blank) | 43.402405 | T2.1b |
| 2026-11-29 | Ko'Kwel Wharf (Coquille Indian Tribe) | `lon` | (blank) | -124.219084 | T2.1b |
| 2026-11-29 | Ko'Kwel Wharf (Coquille Indian Tribe) | `coord_source` | not recorded: no primary-source coordinate opened in T2.1 (fill before T2.6 needs it) | Applicant-stated GPS for the Ko'Kwel Wharf (2375 Tremont, North Bend) in the ConnectOregon application on ODOT's site; https://oregon.gov/odot/Planning/Connect_Oregon_Applications/3M0502%20Ko%27Kwel%20Wharf%20Improvements%20Project%20-%20Marine%20Dock%20Facilties.pdf | T2.1b |
| 2026-11-29 | Swinomish tribal port (Swinomish Port Authority) | `coord_source` | not recorded: no primary-source coordinate opened in T2.1 (fill before T2.6 needs it) | not recorded: no primary-source coordinate found in T2.1b (NMFS consultation and Ecology CZM letter give no point); left blank rather than guessed | T2.1b |
| 2026-11-29 | Washington State Department of Transportation (Washington St | `decision` | deferred | rejected | T2.1b |
| 2026-11-29 | Tulalip Tribes (Tulalip Bay marina) | `decision` | deferred | added | T2.1b |
| 2026-11-29 | Tulalip Tribes (Tulalip Bay marina) | `coord_source` | (blank) | not recorded: no primary-source coordinate opened in T2.1b (fill before T2.6 needs it) | T2.1b |
| 2026-11-29 | Tulalip Tribes (Tulalip Bay marina) | `port_id` | (blank) | WA-add-tulalip | T2.1b |
| 2026-11-29 | Lummi Nation (Lummi tribal harbor/docks) | `decision` | deferred | added | T2.1b |
| 2026-11-29 | Lummi Nation (Lummi tribal harbor/docks) | `coord_source` | (blank) | not recorded: no primary-source coordinate opened in T2.1b (fill before T2.6 needs it) | T2.1b |
| 2026-11-29 | Lummi Nation (Lummi tribal harbor/docks) | `port_id` | (blank) | WA-add-lummi | T2.1b |
| 2026-11-29 | Suquamish Tribe (Suquamish dock) | `decision` | deferred | added | T2.1b |
| 2026-11-29 | Suquamish Tribe (Suquamish dock) | `coord_source` | (blank) | not recorded: no primary-source coordinate opened in T2.1b (fill before T2.6 needs it) | T2.1b |
| 2026-11-29 | Suquamish Tribe (Suquamish dock) | `port_id` | (blank) | WA-add-suquamish | T2.1b |
| 2026-11-29 | Port Gamble S'Klallam Tribe | `decision` | deferred | added | T2.1b |
| 2026-11-29 | Port Gamble S'Klallam Tribe | `coord_source` | (blank) | not recorded: no primary-source coordinate opened in T2.1b (fill before T2.6 needs it) | T2.1b |
| 2026-11-29 | Port Gamble S'Klallam Tribe | `port_id` | (blank) | WA-add-port-gamble | T2.1b |
| 2026-11-29 | Squaxin Island Tribe | `decision` | deferred | added | T2.1b |
| 2026-11-29 | Squaxin Island Tribe | `coord_source` | (blank) | not recorded: no primary-source coordinate opened in T2.1b (fill before T2.6 needs it) | T2.1b |
| 2026-11-29 | Squaxin Island Tribe | `port_id` | (blank) | WA-add-squaxin-arcadia | T2.1b |
| 2026-11-29 | Quinault Indian Nation (Taholah) | `decision` | deferred | rejected | T2.1b |
| 2026-11-29 | Jamestown S'Klallam Tribe (Sequim Bay) | `decision` | deferred | rejected | T2.1b |
| 2026-11-29 | Shoalwater Bay Indian Tribe (Tokeland) | `decision` | deferred | rejected | T2.1b |
| 2026-11-29 | Lower Elwha Klallam Tribe | `decision` | deferred | rejected | T2.1b |
| 2026-11-29 | Nisqually Indian Tribe | `decision` | deferred | rejected | T2.1b |
