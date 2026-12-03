# Coverage check: competitive awards per harbor (T2.2 part 1, Gate 2 early read)

T2.2 part 1, chat 3, 2026-12-02. This covers automatic matching only. No hand review has been done (that is part 2). Every number here comes from **coverage run 3** (commit `327630a`, run at 2026-12-02 20:59:44 UTC, input checksums in Appendix A0). Runs 1 and 2 had bugs. Their numbers appear only in §8, to show what each fix changed. Dollars are nominal. Per P13, they are reported for the core harbors and for core plus additions, never as an all-Pacific total.

**Terms.** A *candidate* is an award that the automatic matching links to a harbor. Each award–harbor link is a *pair*, and one award can be a candidate for several harbors. The candidate kinds and measures are:

- **entity_pass:** the award's UEI or DUNS matches a harbor-specific owner, operator or tenant, and the location check agrees.
- **govwide:** the match is through a government-wide UEI (city, county or tribal government) or a parent UEI, and the location check agrees.
- **entity_fail:** the ID matches but the location check disagrees.
- **kw_only:** the award has a harbor keyword and is located in the harbor's county, with no entity match. Every harbor in that county gets the pair.
- **Broad** = any candidate. **Strict** = entity_pass with the keyword flag. **Strict (government-wide)** = govwide with the keyword flag, which is Gate 1's rule for parent matches entering the review queue.

The totals cover PIDP, RAISE/BUILD/TIGER, INFRA, BRIC, PDM competitive, EDA Public Works and EAA, NOAA OCM resilience, FWS BIG and EPA Clean Ports. Left out of the totals: PSGP (robustness only), Sea Grant, `other_11473` and `other_20823`.

## 1. How many harbors have a candidate

| Core harbors (58) | Broad | Broad without keyword-only | Strict | Strict (gov-wide) |
| --- | --- | --- | --- | --- |
| All 58 | **51 (88%)** | 30 (52%) | **21 (36%)** | 5 (9%) |
| 36 with a harbor-specific UEI | 32 (89%) | 22 (61%) | **21 (58%)** | 2 (6%) |
| 21 with only a government-wide UEI | 18 (86%) | 8 (38%) | 0 (by construction) | 3 (14%) |
| 1 with no UEI (Nahcotta) | 1 | 0 | 0 | 0 |
| *Added harbors (10, non-core)* | *10* | *7* | *3* | *1* |

- **Broad is mostly a county measure.** 21 of the 51 core harbors are in broad only because of keyword-only pairs. Those are keyword-flagged awards anywhere in the harbor's county. This is clearest for BIG, whose facility rows carry no UEI: 38 core harbors broad, 8 by entity match. "Broad without keyword-only" (30 of 58) is the better reading of how many harbors have an award tied to their own entity.
- **By program** (A3): FWS BIG reaches the most core harbors (38 broad, 6 strict). After it come EDA EAA (23 broad, 5 strict), PIDP (14 broad, 13 strict) and RAISE (14 broad, 5 strict). Clean Ports reaches 8 strict, and every other program reaches 6 or fewer. **PDM competitive contributes nothing:** its 181 coastal FY2010+ awards have no UEI in OpenFEMA, and none has a harbor keyword in its title. INFRA has no keyword rule in the inventory, so it can never count as strict.
- **By period** (A4): pre-IIJA has 45 broad and 10 strict; IIJA has 27 broad and 12 strict; rollback (FY2025–26) has 22 broad and 12 strict. Strict reach is flat or higher after FY2021 even though the window is shorter, because PIDP and Clean Ports are concentrated in FY2022+. FY2010–13 BIG dollars are incomplete (§4).
- **By channel** (A2): all programs here are competitive. PIDP FY2024+ rows still mix competitive awards with CPF earmarks until T2.4 splits them. Leaving those rows out gives 49 broad and 19 strict.

## 2. Who has zero

Seven core harbors have **no candidate even under broad**: Bodega Bay, Noyo, Shelter Cove, Ventura (harbor-specific UEIs), and Channel Islands, Point Arena, Winchester Bay (government-wide only). Six are in CA and one in OR. By owner they are 3 of 5 county-owned harbors, 2 of 8 harbor districts, 1 of 13 cities and 1 of 26 port districts. By size they are 2 large, 2 medium, 2 small and 1 shared-unit.

**Under strict, 37 of the 58 core harbors have zero** (A5, A6):

- **21 zeros are built into the measure.** Those harbors' owners register only city-, county- or tribe-wide UEIs, so strict cannot count them: all 13 city-owned harbors, 4 of the 5 county-owned (Bodega Bay's county UEI is harbor-specific), both tribal harbors (La Push, Neah Bay), Trinidad and Oceanside. Strict (gov-wide), the variant that can count them, finds 3 of the 21: Avalon, Redondo Beach and Neah Bay.
- **15 zeros are among the 36 harbors that can score.** Six are the OR port districts in shared landing units (Astoria, Bandon, Brookings, Florence, Gold Beach, Port Orford). Eight are in CA: Bodega Bay, Humboldt Bay, Moss Landing, Noyo, Pillar Point, Santa Cruz, Shelter Cove, Ventura. One is in WA (Chinook). By state that is CA 8 of 14, OR 6 of 9 and WA 1 of 13.
- **Nahcotta** has no UEI.

**Size proxy.** The size measure is mean annual ex-vessel value for 2019–24, from the inventory's `port_month.csv` at `53778ae`, cut into terciles. `ports.csv` at that commit has no numeric size field. The proxy is harbor-level only for 34 harbors (all of CA plus 4 in OR). The 16 WA harbors have Dungeness crab data only, pooled over regional PacFIN groups. 8 OR harbors share an ODFW group. The proxy also measures landings, not facility size.

Among the 34 sized harbors, strict zeros run 11 of 12 small, 9 of 11 medium and 5 of 11 large. But most small harbors are city- or county-owned and can't score on strict. Among harbor-specific harbors with a size, strict zeros are 1 of 2 small, 3 of 5 medium and 4 of 10 large, which is too few to separate size from owner type.

## 3. Concentration, county lines, review queue

- **Top-5 share of nominal dollars, core:**

  | Measure | With LA/LB | Without LA/LB |
  | --- | --- | --- |
  | Broad | 68.2% of $1,288.0M | 43.2% of $648.5M |
  | Strict | 84.7% of $818.0M | 73.6% of $355.2M |

  Clean Ports (FY2025–26) alone puts $411.7M of strict dollars at LA/LB. Broad dollars count each keyword-only award at every harbor in its county, so strict is the better concentration figure. Two harbors (Santa Barbara, Depoe Bay) have net-negative broad dollars from de-obligations; they are clipped to $0 in the shares.
- **County lines:** 1 core candidate fails the location check, and its county doesn't border the harbor's county, so 0 candidates fail only on an adjacent county. That one is Port of Grays Harbor's PIDP award `693JF72444090` at Eureka, the known misapplied UEI, which gets an override in part 2. The Census `county_adjacency2025.txt` file is on your Mac (sha256 `8233d2ae…`) but **has no manifest row yet**.
- **Review queue for part 2, under the Gate 1 workflow:** every entity match and keyword hit is reviewed, and parent matches only with a keyword or a location match. For the programs in the totals the queue is **132 unique awards (201 award–harbor pairs) for core, and 173 awards (257 pairs) for core + added**. At 0.85 min per award that is about **1.9 to 2.5 person-hours, or 2.8 to 3.6 if each pair is reviewed**. The 0.85 min is T1.3's untimed estimate. PSGP, if reviewed for robustness, adds 520 awards (about 7.4 h). The queue is far above T1.3's pilot (about 55 awards), but still small.

## 4. FWS BIG caveats

- **FY2010–21 Tier 2 lists are not collected** (archived PDFs). So BIG dollars for FY2010–13 are incomplete: USAspending holds only later actions, and 12 of the 44 BIG awards in core pairs are flagged `amount_incomplete`. Harbor counts are less affected than dollars.
- **Tier 1 vs Tier 2.** Tier 1 rows are in the counts. FWS describes Tier 1 as non-competitive at the national level, a capped amount per state each year: $200,000 in the 2016 announcement, $300,000 per state by 2024. States may rank projects within the state. Tier 2 is nationally competitive, up to $1.5M per project (FWS press releases 2016-03 and 2024-04; FY2014 Tier 2 RFA). Core candidates by tier:

  | Tier | Awards | Core harbors, broad | Core harbors, strict |
  | --- | --- | --- | --- |
  | Tier 1 | 19 | 20 | 1 |
  | Tier 2 | 14 | 17 | 3 |
  | Tier 1 + 2 (Bandon FY2022) | 1 | 2 | 0 |
  | Tier not stated | 10 | 15 | 3 |

  "Tier not stated" is mostly FY2014–17 awards whose description doesn't name a tier. Because Tier 1 is not a national competition, you may want BIG Tier 1 out of the competitive channel or reported as a sensitivity case. That's your call.
- **21 BIG facility rows are out of coverage** (A10; dollars are USAspending obligations, net):

  | Group | Awards | Dollars |
  | --- | --- | --- |
  | Inland (Sacramento Delta, Columbia River) | 12 | $2,489,155 |
  | Statewide, no single facility (admin, travel, GIS, education, unspecified Tier 1) | 7 | $389,098 |
  | Unlocated | 2 | $1,497,450 |

  Notes on these rows:
  - The two unlocated awards are `F17AP00247`, $1,349,623 to CA State Parks with no description, and `F22AP01447`, $147,827 for Mason's Resort dock string in WA with no location. Neither can be ruled out as being at a core harbor until FWS's FY2017/18 and FY2022 lists are checked.
  - `F18AP00249` (WA Tier 1, "multiple projects") is partly placed through its subawards (Port of Friday Harbor, not a core harbor).

## 5. NCRF: pending

NFWF National Coastal Resilience Fund awards are not in this check. NFWF publishes its slates as one PDF per year, which means extracting them by hand, and chat 2 had no time for it. The inventory already rates NCRF low for harbor relevance (nature-based projects). It is listed for part 2 if you keep the program.

## 6. Traps (flagged, not resolved)

- **Tulalip → Blaine:** none of Tulalip's awards fall at WA-blaine. Blaine's candidates are Port of Bellingham awards. Tulalip's own awards (RAISE FY2026 $4.98M, NOAA OCM $0.5M, others) are govwide pairs at WA-add-tulalip only. Whether any of them pays for the Blaine fishermen's docks needs the award text in part 2.
- **Noyo's UEI type:** Noyo has zero candidates under every measure. Its only UEI (`KFQ4JZBJTC75`, medium confidence, typed not-for-profit in SAM) matches no award in the pull, so a wrong or unused UEI can't be told apart from a harbor with no awards.
- **Quinault / RPMM at Westport:** no candidate pair names Quinault or RPMM. Quinault's 2020 BRIC awards are in OpenFEMA but unmatched, because Quinault has no crosswalk row and the titles have no harbor keyword. Westport's candidates are all Port of Grays Harbor awards.
- **Lummi Fisherman's Cove (~$10.9M):** still not identified. Lummi's govwide pairs are EDA Public Works FY2010 $1.6M (Gateway Center), EDA EAA FY2022 $4.625M (artisan marketplace), EDA EAA FY2020 $0.15M and two BRIC FY2020 awards. None names Fisherman's Cove.

## 7. Program-gap evidence for the zero-award harbors

Evidence only, no new pulls. The seven broad-zero harbors are in Sonoma, Mendocino, Humboldt, Ventura and Douglas (OR) counties.

- **FMA (97.029):** from T2.5a's existing 2026-11-18 OpenFEMA snapshot (all programs). In those five counties, FMA FY2010+ awards went to county flood-elevation programs (Sonoma) and to state management and capacity projects. City of Reedsport got one in Douglas County ($100,000, FY2017). No FMA subapplication there is from a harbor owner or has a harbor title.
- **Fishery disaster assistance:** no data in the project. The money goes through states and tribes, and states choose how it is spent. The inventory marks it "Maybe; some infrastructure use possible."
- **Clean Vessel Act:** no data in the project. The grants are small, formula or pump-out money located at harbors. The inventory marks it "Maybe."
- **USDA RD Community Facilities:** no data in the project. The inventory notes it "could fund rural harbor facilities; not checked." Several broad-zero harbors are rural (Shelter Cove, Point Arena, Noyo).
- **Marine Highway (`other_20823`):** 3 Pacific coastal-county primes:
  - NWSA, FY2020, $1.5M (Tacoma, added harbor)
  - Port of San Diego, FY2025, $5.55M (berths for a Pacific Northwest–Southern California barge service)
  - Tidewater Barge Lines, FY2025, $4.17M (Clark County, WA)

  None is at a zero-award harbor.

## 8. Runs and fixes

- **Run 1** (`f890558`, 20:54:35 UTC): bug found. Subawards whose prime had an entity match (Port of Oakland and POLA Clean Ports subawards to terminal operators) became keyword-only candidates at every harbor in the subrecipient's county. That gave 55 extra pairs, 30 awards, and pushed Avalon, Redondo Beach, Marina del Rey and Berkeley into the broad top 5.
- **Run 2** (`e22d99b`, 20:56:21 UTC) fixed that. Pairs went from 1,349 to 1,294 and core broad dollars from $2,897.1M to $1,174.2M; harbor shares were unchanged. Then a second bug was found: the inventory's RAISE keyword rule is written without parentheses, so `harbor_regex` read it as "no rule" and RAISE was never keyword-flagged.
- **Run 3** (`327630a`, 20:59:44 UTC) is the reported run. `harbor_regex` now reads that form. Until `process` is re-run on the Mac, coverage recomputes the RAISE flag from the award description: 15 of 104 RAISE rows are flagged. Pairs went from 1,294 to 1,309. Strict core went from 20 to 21 (Garibaldi's FY2014 Commercial Avenue wharf award) and strict over the 36 from 55.6% to 58.3%. Strict dollars went from $769.2M to $818.0M and broad dollars from $1,174.2M to $1,288.0M. Broad and strict (gov-wide) harbor counts did not change.

## 9. What this means for Gate 2

These are the facts the decision turns on:

- **Any candidate:** 51 of 58 core harbors (88%) under broad, but only 30 (52%) once county-level keyword-only pairs are removed.
- **Strict:** 21 of 58 (36%). That is 21 of the 36 harbors whose owner has a harbor-specific UEI (58%), and by construction 0 of the 22 others. Strict (gov-wide) adds 3 of those 22.
- **Zeros by owner type:** under strict, the zeros follow owner type because of how the measure is defined. All city- and tribe-owned harbors and all county-owned harbors read zero on strict, and only 3 of those 21 government-wide-UEI harbors score on the gov-wide variant.
- **Zeros among harbors that can score:** strict zeros fall in OR (6 of 9, all shared-landing-unit port districts) and CA (8 of 14), not in WA (1 of 13).
- **Zeros by size:** they do not clearly follow size. Broad zeros are 2 large, 2 medium, 2 small and 1 shared-unit, and size is unmeasured for WA and for 8 OR harbors.
- **What part 2 decides:** dollars are concentrated (strict top-5 share is 85% with LA/LB, 74% without). Hand review in part 2 decides how many broad and strict candidates are real; T1.3 measured 59% precision for automatic matches and 75% for match + location + keyword.

## Appendix (tables from run 3)

Generated by `uv run python -m harborfund.link.coverage_report` from data/processed/coverage_check/. Percentages are of the row's harbor count; "candidate $ (pairs)" counts an award once per harbor it is a candidate for.

### A0. Run record

Commit `327630a423bc62311992782721d654f1ff405c27` (worktree clean), run 2026-12-02T20:59:44Z. Inputs (sha256, first 12): harbor_universe.csv `097126e89ea8`; harbor_entity_crosswalk.csv `b29842777155`; usaspending_competitive/prime_awards.csv `a05536c70f70`; subawards.csv `488f01b85a75`; agency_lists/fws_big_awards.csv `6da2d9144f8e`; bric_pacific_subapplicants.csv `7db4b3360305`; inventory port_month.csv @53778ae `db994ccfdec5`; census county_adjacency2025.txt `8233d2aed342`. Full record in summary.json → `run_record`.

### A1. Share of harbors with >=1 candidate

| set | harbors | broad | broad excl. keyword-only | strict | strict (gov-wide) |
| --- | --- | --- | --- | --- | --- |
| Core, all 58 | 58 | 51 (88%) | 30 (52%) | 21 (36%) | 5 (9%) |
| Core with harbor-specific UEI | 36 | 32 (89%) | 22 (61%) | 21 (58%) | 2 (6%) |
| Core, government-wide UEI only | 21 | 18 (86%) | 8 (38%) | 0 (0%) | 3 (14%) |
| Core, no UEI | 1 | 1 (100%) | 0 (0%) | 0 (0%) | 0 (0%) |
| Added (non-core) | 10 | 10 (100%) | 7 (70%) | 3 (30%) | 1 (10%) |

### A2. By channel (core)

| channel | harbors | broad | broad excl. keyword-only | strict | strict (gov-wide) |
| --- | --- | --- | --- | --- | --- |
| competitive (all rows) | 58 | 51 (88%) | 30 (52%) | 21 (36%) | 5 (9%) |
| competitive, excl. PIDP FY2024+ (CPF not yet split) | 58 | 49 (84%) | 27 (47%) | 19 (33%) | 4 (7%) |
| PIDP FY2024+ only (competitive + CPF mixed) | 58 | 11 (19%) | 11 (19%) | 9 (16%) | 2 (3%) |

### A3. By program (core)

| program_id | harbors | broad | broad excl. keyword-only | strict | strict (gov-wide) | awards | candidate $ (pairs) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| bric | 58 | 3 (5%) | 3 (5%) | 1 (2%) | 0 (0%) | 5 | 0.7M |
| eda_eaa | 58 | 23 (40%) | 12 (21%) | 5 (9%) | 0 (0%) | 25 | 103.8M |
| eda_public_works | 58 | 6 (10%) | 5 (9%) | 3 (5%) | 1 (2%) | 6 | 9.3M |
| epa_clean_ports | 58 | 9 (16%) | 8 (14%) | 8 (14%) | 0 (0%) | 10 | 592.0M |
| fws_big | 58 | 38 (66%) | 8 (14%) | 6 (10%) | 2 (3%) | 44 | 19.3M |
| infra | 58 | 1 (2%) | 1 (2%) | 0 (0%) | 0 (0%) | 1 | 9.8M |
| noaa_ocm_resilience | 58 | 3 (5%) | 0 (0%) | 0 (0%) | 0 (0%) | 2 | 11.2M |
| pidp | 58 | 14 (24%) | 14 (24%) | 13 (22%) | 2 (3%) | 21 | 298.6M |
| raise_build_tiger | 58 | 14 (24%) | 8 (14%) | 5 (9%) | 1 (2%) | 18 | 243.3M |

### A4. By period (core)

| period | harbors | broad | broad excl. keyword-only | strict | strict (gov-wide) | awards | candidate $ (pairs) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| IIJA | 58 | 27 (47%) | 17 (29%) | 12 (21%) | 3 (5%) | 34 | 279.0M |
| pre-IIJA | 58 | 45 (78%) | 21 (36%) | 10 (17%) | 1 (2%) | 67 | 224.3M |
| rollback | 58 | 22 (38%) | 14 (24%) | 12 (21%) | 2 (3%) | 31 | 784.5M |

### A5. Zeros (core): zero / harbors

| dimension | value | broad | strict | strict_govwide |
| --- | --- | --- | --- | --- |
| uei_group | government_wide_only | 3/21 | 21/21 | 18/21 |
| uei_group | harbor_specific | 4/36 | 15/36 | 34/36 |
| uei_group | no_uei | 0/1 | 1/1 | 1/1 |
| owner_type | city | 1/13 | 13/13 | 11/13 |
| owner_type | city;harbor_district | 0/1 | 1/1 | 0/1 |
| owner_type | city;tribal_government | 0/1 | 1/1 | 1/1 |
| owner_type | city_department | 0/2 | 0/2 | 1/2 |
| owner_type | county | 3/5 | 5/5 | 5/5 |
| owner_type | harbor_district | 2/8 | 5/8 | 8/8 |
| owner_type | port_district | 1/26 | 10/26 | 26/26 |
| owner_type | tribal_government | 0/2 | 2/2 | 1/2 |
| state | CA | 6/30 | 24/30 | 26/30 |
| state | OR | 1/12 | 9/12 | 12/12 |
| state | WA | 0/16 | 4/16 | 15/16 |
| size_class | large | 2/11 | 5/11 | 9/11 |
| size_class | medium | 2/11 | 9/11 | 11/11 |
| size_class | no all-species value | 0/16 | 4/16 | 15/16 |
| size_class | shared unit | 1/8 | 8/8 | 8/8 |
| size_class | small | 2/12 | 11/12 | 10/12 |

### A6. Zero harbors by UEI group

- **broad, government_wide_only** (3): CA-channel-islands, CA-point-arena, OR-winchester-bay
- **broad, harbor_specific** (4): CA-bodega-bay, CA-noyo-harbor, CA-shelter-cove, CA-ventura
- **strict, government_wide_only** (21): CA-avalon, CA-berkeley, CA-channel-islands, CA-dana-point, CA-huntington-harbour, CA-marina-del-rey, CA-mission-bay, CA-monterey, CA-morro-bay, CA-newport-beach, CA-oceanside, CA-point-arena, CA-redondo-beach, CA-santa-barbara, CA-trinidad, CA-vallejo, OR-depoe-bay, OR-warrenton, OR-winchester-bay, WA-la-push, WA-neah-bay
- **strict, harbor_specific** (15): CA-bodega-bay, CA-humboldt-bay, CA-moss-landing, CA-noyo-harbor, CA-pillar-point, CA-santa-cruz, CA-shelter-cove, CA-ventura, OR-astoria, OR-bandon, OR-brookings, OR-florence, OR-gold-beach, OR-port-orford, WA-chinook
- **strict, no_uei** (1): WA-nahcotta
- **strict_govwide, government_wide_only** (18): CA-berkeley, CA-channel-islands, CA-dana-point, CA-huntington-harbour, CA-marina-del-rey, CA-mission-bay, CA-monterey, CA-morro-bay, CA-newport-beach, CA-oceanside, CA-point-arena, CA-santa-barbara, CA-trinidad, CA-vallejo, OR-depoe-bay, OR-warrenton, OR-winchester-bay, WA-la-push
- **strict_govwide, harbor_specific** (34): CA-bodega-bay, CA-crescent-city, CA-moss-landing, CA-noyo-harbor, CA-pillar-point, CA-port-hueneme, CA-port-san-luis, CA-san-diego-bay, CA-san-francisco, CA-santa-cruz, CA-shelter-cove, CA-ventura, OR-astoria, OR-bandon, OR-brookings, OR-charleston, OR-florence, OR-garibaldi, OR-gold-beach, OR-newport, OR-port-orford, WA-anacortes, WA-bay-center, WA-bellingham, WA-blaine, WA-chinook, WA-everett, WA-ilwaco, WA-la-conner, WA-port-angeles, WA-port-townsend, WA-seattle, WA-tokeland, WA-westport
- **strict_govwide, no_uei** (1): WA-nahcotta

### A7. Concentration (core, nominal $)

| measure | set | total | top-5 | top-5 share | top-5 harbors |
| --- | --- | --- | --- | --- | --- |
| broad | with LA/LB | 1,288.0M | 879.1M | 68.2% | CA-los-angeles-long-beach, CA-san-francisco, WA-anacortes, CA-port-hueneme, WA-port-angeles |
| broad | without LA/LB | 648.5M | 280.0M | 43.2% | CA-san-francisco, WA-anacortes, CA-port-hueneme, WA-port-angeles, OR-charleston |
| strict | with LA/LB | 818.0M | 692.6M | 84.7% | CA-los-angeles-long-beach, WA-anacortes, CA-san-francisco, CA-port-hueneme, WA-port-angeles |
| strict | without LA/LB | 355.2M | 261.5M | 73.6% | WA-anacortes, CA-san-francisco, CA-port-hueneme, WA-port-angeles, WA-westport |

### A8. Review queue (Gate 1 workflow)

| programs | harbors | award-harbor pairs | unique awards | person-hours (unique awards x 0.85 min) | person-hours (pairs) |
| --- | --- | --- | --- | --- | --- |
| Programs in totals | core | 201 | 132 | 1.9 | 2.8 |
| Programs in totals | core + added | 257 | 173 | 2.5 | 3.6 |
| PSGP (robustness only) | core | 889 | 445 | 6.3 | 12.6 |
| PSGP (robustness only) | core + added | 1022 | 520 | 7.4 | 14.5 |
| Sea Grant, other_11473, other_20823 (not in totals) | core | 21 | 21 | 0.3 | 0.3 |
| Sea Grant, other_11473, other_20823 (not in totals) | core + added | 30 | 30 | 0.4 | 0.4 |

### A9. FWS BIG candidates by tier (core)

| tier | awards | core harbors (broad) | core harbors (entity match) | core harbors (strict) | candidate $ (pairs) |
| --- | --- | --- | --- | --- | --- |
| 1 | 19 | 20 | 3 | 1 | 3,666,216 |
| 1;2 | 1 | 2 | 0 | 0 | 1,809,566 |
| 2 | 14 | 17 | 3 | 3 | 12,906,862 |
| not stated | 10 | 15 | 3 | 3 | 881,860 |

### A10. FWS BIG facility rows left out of coverage

| class | awards | usd |
| --- | --- | --- |
| inland | 12 | 2,489,155 |
| statewide / no single facility | 7 | 389,098 |
| unlocated | 2 | 1,497,450 |

| award_id | fy | tier | state | facility | class | usd_nominal |
| --- | --- | --- | --- | --- | --- | --- |
| F11AP00969 | 2013 | 1 | CA | City of Sacramento transient restroom | inland | -100000.0 |
| F17AP00247 | 2018 |  | CA | (no description) | unlocated | 1349623.0 |
| F18AP00358 | 2018 | 2 | CA | City of West Sacramento | inland | 1500000.0 |
| F19AP00228 | 2019 | 1 | CA | City of Isleton | inland | 0.0 |
| F13AP00205 | 2013 | 1 | OR | St Helens courthouse docks | inland | 100000.0 |
| F13AP01061 | 2013 |  | OR | Port of Arlington fuel and transient float | inland | 190191.0 |
| F14AP00137 | 2014 | 1 | OR | Port of Arlington utilities | inland | 100000.0 |
| F11AP00686 | 2015 | 1 | OR | BIG Tier 1 FY2011 (unspecified) | statewide / no single facility | -251.0 |
| F15AP00070 | 2015 | 1 | OR | Design/permitting/outreach | statewide / no single facility | 70655.12 |
| F16AP00264 | 2016 |  | OR | Sandy Beach debris boom | inland | 137322.62 |
| F18AP00248 | 2018 | 1 | OR | Education/maintenance | statewide / no single facility | 78919.72 |
| F19AP00335 | 2019 | 1 | OR | Chinook Landing dock | inland | 200000.0 |
| F23AP03404 | 2023 | 1 | OR | Sandy Beach transient tie-up | inland | 200000.0 |
| F13AP00206 | 2013 | 1 | WA | Port of Camas-Washougal | inland | 12923.0 |
| F14AP00177 | 2014 |  | WA | Columbia Point Marina (Richland) | inland | 72905.0 |
| F11AP00483 | 2015 |  | WA | GIS transient boating database | statewide / no single facility | -8290.0 |
| F18AP00249 | 2018 | 1 | WA | Tier 1 multiple projects | statewide / no single facility | 199186.21 |
| F21AP01804 | 2021 | 1 | WA | Marina fuel dock renovation (Camas-Washougal) | inland | 75813.0 |
| F21AP02852 | 2021 |  | WA | Staff travel | statewide / no single facility | 12878.1 |
| F22AP01447 | 2022 |  | WA | Mason's Resort dock string | unlocated | 147827.0 |
| F24AP01083 | 2024 |  | WA | Administration | statewide / no single facility | 36000.0 |
