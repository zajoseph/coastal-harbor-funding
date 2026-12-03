# USACE navigation and dredging sources: coverage report (T2.3 chat 1)

Status: draft for the user's source decision. Nothing has been ingested. Pages opened 2026-12-03; URLs and dates are listed in the handoff (claude/handoffs/T2.3_usace-sources_2026-12-03.md).

## 1. Summary and recommendation

- **The Dredging Information System (DIS) has been retired.** Its public site (ndc.ops.usace.army.mil/dis/) now carries a banner saying DIS is no longer updated, its data runs through **31 August 2026**, and contract, solicitation and bid data have moved to USACE's **Dredging Quality Management (DQM)** site (dqm.usace.army.mil). DIS still serves one JSON file of jobs per fiscal year, **FY2000–FY2026**, for every district.
- **DIS measures dredging jobs, not funding.** In the Pacific districts it records each job's cost and cubic yards, including the Corps's own hopper dredges (in-house jobs, 817 of 1,436 Pacific records). It has no jetty, breakwater or structure work. Many records have no cost, and multi-harbor jobs aren't split by harbor. GAO-15-810 found DIS cost data not reliable enough to total.
- **USACE work plans give project-level allocations by account and fiscal year, FY2011–FY2026**, as PDF tables. Each table row is a project (e.g. "CRESCENT CITY HARBOR, CA") with the budget request, the congressional explanatory-statement amount, any additional work-plan funding and the total allocation. This is the quantity H2 is about, and it covers jetty and breakwater O&M and Construction, which DIS doesn't.
- **Recommendation (your call; the decisions log names DIS/NDC):** use the **work plans (O&M and Construction, FY2011–FY2026) as the main source** for the appropriated channel, with **DIS jobs FY2010–FY2026 as the cross-check** (and as the measure of dredging actually done). FY2010 has no work plan; it needs the FY2010 appropriations conference tables or the FY2012 budget justification's "FY2010 actual" column (§4). If you'd rather keep dredging work as the outcome, DIS is usable, but every harbor-year would need the caveats in §2.

## 2. Per-source coverage

| Source | Years | Unit and key fields | What the dollars measure | Download route | Small-harbor coverage |
| --- | --- | --- | --- | --- | --- |
| **DIS jobs** (ndc.ops.usace.army.mil/dis/, "Reports") | FY2000–FY2026 (data through 31 Aug 2026; no updates after) | One row per dredging job: district, FY, job name and key, job type (Contracted / In-house), status, work class (maintenance / new work), dredging and placement locations, dates (bid, award, start, end), estimated and actual cubic yards, total cost, IGE, winning bid, contractor and UEI, contract number, funding type (Federal / Non-Federal / Work for Others), dredge names. 32 report columns; ~70 JSON fields | **Total cost** = job cost (contract cost, or plant cost for in-house jobs); **winning bid** = contract award. Not appropriations or obligations | Browser report with CSV "Download"; underlying static files `/dis/jobs/<FY>.json` and `/dis/lookups.json`, readable by script from a browser session (the cloud workspace can't reach the host; not tried from your Mac) | Yes, where USACE dredges: Noyo, Port Orford, Depoe Bay, Chetco, Rogue, Coquille, Siuslaw, Umpqua, Quillayute, Baker Bay all appear. No rows where the federal project has no dredging (see §3) |
| **DQM** (dqm.usace.army.mil, Reports → Awards by Fiscal Year, Recent Awards; Browse → Jobs, Contracts) | Award counts FY1990–FY2027; the page says some years are incomplete "until their older records are added" | Contract awards: district, contractor, set-aside, award dollars; job and contract pages | Contract award dollars | Browser, PDF or CSV download | Contracts only; in-house hopper work not checked here |
| **NDC "Actual Dredging Cost Data 1963–2018"** (cited by CRS IN11133) | FY1963–FY2018 | National and district totals of dredging cost and cubic yards (federal / non-federal / work for others) | Expenditure on dredging | PDF in the USACE digital library | **No project detail** (summary tables). Not usable for harbor-level panels |
| **NDC "Dredging Contracts Awarded" PDFs** (archived, UNT web archive) | FY1994–FY2011 | Job name, dredge type, bid date, cubic yards, IGE, winning bid, bidder, number of bids | Contract award | PDF | Contracts only; superseded by DIS JSON for these years |
| **Civil Works work plans** (usace.army.mil/Missions/Civil-Works/Budget → Work Plans; files in USACE digital library collection p16021coll6) | FY2011–FY2026 (FY2010 none) | One row per project or program: state, division, business program (NHD deep-draft / NHS shallow-draft navigation, etc.), project, FY budget request, explanatory-statement amount, additional work-plan amount, **total FY allocation**, summary of work. Separate files for Investigations, Construction, O&M, MR&T, FUSRAP; FY2025 adds a separate CAP work plan | **Allocation** of the year's appropriation to the project | PDF (scripted text extraction will be needed; the library's full-text field is cut off at ~124k characters, which reaches only North Carolina in the FY2024 O&M plan, so the PDFs themselves must be downloaded) | Yes: FY2024 O&M lists Bodega Bay $20,000, Crescent City Harbor $6,494,000, Morro Bay $14,464,000, Pillar Point $20,000, Port San Luis $763,000, Moss Landing $20,000. Very small amounts are often condition surveys; "PROJECT CONDITION SURVEYS, CA" ($515,000) is a statewide line not split by harbor |
| **Budget justification sheets and Press Book** (same page, "Budget Information") | FY2021–FY2027 on the page; earlier years in the digital library (§4) | Press Book: project-level budget request by account; justification sheets: project narratives with prior-year allocations | **President's request** (Press Book); justification sheets also show prior-year allocation | PDF | Only projects in the President's budget; small harbors are often funded by Congress or the work plan, not the request |
| **USAspending contracts** | FY2008+ | Contract actions (PIID, obligation, place of performance) | Obligation | API (scripted) | Cross-check only (settled) |

### DIS checks run in this chat (Pacific districts SPL, SPN, NWP, NWS; FY2010–FY2026; cancelled jobs dropped)

- 1,436 Pacific job records FY2000–FY2026 (NWP 982, SPN 223, NWS 134, SPL 97); 1,383 are maintenance dredging.
- Records without a total cost: 21 of 69 in FY2010, 40 of 63 in FY2026 (still open), 3–22 in other years. Funding type is blank on 806 records.
- Multi-harbor jobs exist ("GARIBALDI_DEPOE BAY" FY2009, "NORTH COAST PIPELINE" FY2014), so harbor assignment needs hand rules.
- A job can be funded by the harbor owner: Port Orford Hoist FY2014 is marked Non-Federal.
- Placeholder rows exist (Crescent City FY2010, contract field "Moved to Another FY").

## 3. Sample harbors

DIS = jobs found by name in Pacific DIS, FY2010–FY2026; WP = FY2024 O&M work plan allocation (CA only, as the text extract stops before OR/WA); WCSC = listed in the 2023 Region 4 port/waterway list.

| Harbor (size) | DIS | WP FY2024 | WCSC 2023 |
| --- | --- | --- | --- |
| Los Angeles–Long Beach (large) | 2 jobs, $8.7M (port-funded dredging dominates) | $112.1M allocated (incl. $97.1M additional) | Port of Los Angeles; Port of Long Beach |
| Humboldt Bay (large-mid) | 31 jobs (20 in-house), $132.5M, 15 FYs | $6.7M | Humboldt Bay Harbor (port); Humboldt Harbor and Bay (waterway-type project) |
| Newport OR / Yaquina (mid) | 100 jobs (99 in-house), $156.1M, 17 FYs | not in extract | Yaquina Bay and Harbor; Yaquina River |
| Crescent City (mid) | 4 contract jobs (FY2011, 2019, 2020, 2024), $8.7M | $6.5M | Crescent City Harbor |
| Morro Bay (mid) | 19 jobs (17 in-house), $46.6M, 17 FYs | $14.5M | Morro Bay Harbor |
| Noyo (small) | 2 contract jobs (FY2016, FY2020), ~$1.0M | **no row** | Noyo River (waterway) |
| Port San Luis (small) | **0 jobs** | $763,000 | **not listed** |
| Port Orford (small) | 11 jobs, $13.3M | not in extract | Port Orford |
| Neah Bay, Port Angeles, Blaine, Anacortes, Port Townsend | 0 jobs | not in extract | listed |
| Dana Point, Redondo (King Harbor) | 0 jobs | $11.0M and $10.0M (likely breakwater work, not dredging; not checked) | Redondo listed; Dana Point not |

Reading: DIS shows dredging where USACE dredges every year (Oregon bar channels, Morro Bay) and misses federal spending that isn't dredging (Dana Point, Redondo, Port San Luis). Harbors with no federal project (Trinidad, Shelter Cove, Point Arena, Avalon) are structural zeros in both sources and should be coded that way, not as missing data.

## 4. Budget sources in detail

**What exists, by year** (USACE digital library collection p16021coll6, title search through its API, 2026-12-03):

| Document | Years found | What each row gives |
| --- | --- | --- |
| Work plan, O&M | FY2011, FY2013–FY2026 (FY2012 not found by title; FY2010 none) | Project; budget request; explanatory-statement amount; additional work-plan amount with a numbered "line item of additional funding"; **total allocation**; work summary |
| Work plan, Construction | FY2011–FY2026 (same caveat) | Same columns. CAP sections appear as **national program lines** only (FY2024: "CAP - SECTION 107 NAVIGATION PROGRAM" $1,500,000, plus named items such as Port of Duluth) |
| Budget justification sheets | FY2008–FY2027 | Narrative per **budgeted** project with prior-year allocations (to be confirmed on a Pacific sheet); the route to FY2010 allocations for budgeted projects |
| Press Book | FY2021–FY2027 linked on the budget page; earlier years not found by title search | Budget request by project and account |
| IIJA, DRSAA and other supplemental spend plans | FY2022+ (BBA 2018 and DRA 2019 earlier) | Project allocations of supplemental money; must be added or the FY2022–26 totals are short (IIJA gave USACE O&M money for harbors) |

**Assessment.**
- **Work plans measure what H2 needs:** money the agency allocated to each harbor's federal project in a fiscal year, including Congress's additions and the Corps's own discretionary "additional funding" (the column that best shows USACE choosing between harbors). They also capture jetty, breakwater and survey work at small harbors: Port San Luis's FY2024 $763,000 is for structure surveys and eelgrass mitigation, and DIS has nothing for it.
- **Limits:** (a) PDF tables only; parsing is real work (OCR shouldn't be needed for FY2011+ born-digital files, not yet checked for the earliest); (b) statewide lines ("PROJECT CONDITION SURVEYS, CA", "INSPECTION OF COMPLETED WORKS") aren't split by harbor; (c) a few projects span harbors (e.g. "Los Angeles - Long Beach Harbors" has two rows in FY2024; the second carries line item 3, which Port Hueneme's row describes as donor and energy-transfer port activities); (d) allocations aren't outlays, and funds can be reprogrammed during the year; (e) the meaning of the numbered additional-funding line items is in each PDF's footnotes, which the cut-off text didn't reach.
- **FY2010:** no work plan (the last earmark year). Options: the FY2010 Energy and Water conference report project tables (Congress's allocation, earmarks included, which overlaps T2.4), or the "FY2010 allocation" columns in the FY2011/FY2012 justification sheets (budgeted projects only). I'd use the conference tables and flag earmarked lines for T2.4.
- **Appropriations-act tables:** from FY2012 on, the explanatory statements list only projects in the President's budget plus unnamed "additional funding" pots that the work plan then allocates, so the work plan, not the act, is the complete project-level record. From FY2022, Community Project Funding items in USACE accounts appear in the explanatory statement and in the work plans; they belong to T2.4 and need flagging so they aren't counted twice.

**Recommendation.** Main source: **O&M + Construction work plans FY2011–FY2026, plus FY2010 conference tables, plus supplemental spend plans**, at federal-project level, mapped to harbors by the site rule. Cross-check: **DIS jobs FY2010–FY2026** (dredging done, cost and cubic yards) and USAspending contracts. Reasons: (1) allocation is the decision H2 models; DIS cost is an outcome of that decision mixed with contract prices; (2) the work plans cover non-dredging O&M, which is most of the federal money at several small harbors; (3) DIS is retired and GAO-15-810 found its cost totals unreliable; (4) the work plans run through FY2026 on one consistent layout. Main cost of the switch: PDF parsing for 16 years × 2 accounts, and harbor matching on project names (similar effort to DIS name matching).

## 5. Emerging-harbor minimum (verified statute)

- **Definition, 33 U.S.C. 2238(f):** an "emerging harbor" is a harbor or inland harbor in subsection (a)(2) that "transits less than 1,000,000 tons of cargo annually"; an "emerging harbor project" is a project assigned to one.
- **Older floor, 33 U.S.C. 2238(c)(3)(A):** each year the Secretary allocates for O&M of emerging harbor projects not less than 10% of the funds made available under the section *for FY2012*. Subparagraph (B) (added 2020) allows up to $5,000,000 a year for up to 10 marina or berthing-area dredging projects in emerging harbors.
- **WRDA 2020 §102(a)** (Pub. L. 116-260, div. AA, title I, §102(a), 134 Stat. 2618; codified as a note to 33 U.S.C. 2238): of the funds made available under §2238 (including HMTF appropriations), to the extent practicable and to the extent there are identifiable O&M needs, **not less than 15% for emerging harbor projects** (including eligible breakwater and jetty needs), not less than 13% for the Great Lakes Navigation System, 12% for expanded uses at donor and energy-transfer ports, and not less than 17% for commercial strategic seaports; the rest by equitable allocation. Effective **1 October 2022 (FY2023)**. So the plan's "WRDA 2020 §102, ≥15% from FY2023" is correct, with two qualifiers worth carrying into H4: the share applies to HMTF-eligible O&M funds, and only "to the extent practicable" and where there are identifiable needs.
- Text read on Cornell LII's U.S. Code page for 33 U.S.C. 2238 (statutory note included) and the Justia 2021 U.S. Code PDF; not yet checked against the enrolled Public Law on govinfo.

- **Lists:** I found **no published USACE list of emerging harbors, and no per-harbor or per-year emerging-harbor funding table**. CRS (IF11645, 2020) reports only that, according to the Corps, annual appropriations had met the emerging-harbor and Great Lakes targets: a compliance statement, not a list. Two places may hold the numbers: the annual HMTF report to Congress (WRDA 2020 §103 requires it to go in with the budget, and WRDA 2024 §1206(a)(4) adds a required explanation of how funding complies with §102) and the biennial O&M needs assessment under §2238(c); neither was found online in this chat. The build should (a) build emerging status from WCSC tonnage (<1,000,000 tons a year) by project, and (b) ask for the HMTF reports FY2023+ (a short FOIA, or the Corps's budget office) to get USACE's own classification. Whether USACE uses the latest year, an average, or project versus port tonnage for the 1M-ton test isn't stated in the statute.

## 6. WCSC tonnage

- Route: WCSC page (iwr.usace.army.mil → WCSC → Commerce Data). Three products:
  1. **WCUS Ports and Waterways Web Tool** (ndc.ops.usace.army.mil/wcsc/webpub/): calendar years **2000–2024**, Region 4 (Pacific Coast, Alaska, Hawaii) lists 260 locations for 2023, each a `PORT` or `WATERWAY` with a numeric location ID, commodity tonnage, trips and drafts. Data are static JSON (`data/year/<YYYY>/region/4/locations.json`).
  2. **Manuscript cargo files** (WCUS Parts 1–4): Excel, by waterway code; 2023 current, 2004–2022 archived.
  3. **Ports and States data**: principal ports only, Excel, 2003–2023.
- **Units:** WCSC reports **calendar years**, not fiscal years, and its units are ports (municipal or port-district limits) and waterways (federal project reaches). For emerging-harbor status the waterway/project unit is the one that matches §2238 (harbor projects), so the mapping should prefer the project-type entry where both exist (Humboldt Harbor and Bay rather than Humboldt Bay Harbor).
- **Mapping samples (not built):** Noyo → "Noyo River, CA" (waterway); Port Orford → "Port Orford, OR"; Chetco → "Chetco River, OR"; Garibaldi → "Tillamook Bay and Bar, OR" and "Port of Garibaldi, OR"; Ilwaco → "Columbia River at Bakers Bay, WA"; La Push → "Quillayute River, WA"; Bay Center / Tokeland / Nahcotta → "Willapa River and Harbor, and Naselle River, WA". **No entry** for Port San Luis, Channel Islands, Dana Point, Marina del Rey, Trinidad, Shelter Cove, Point Arena or Avalon in 2023: either no reported cargo (treat as zero tons for the emerging test) or recorded under another name; the build must decide which.

## 7. CAP §107

- **Work plans don't name §107 projects.** The annual Construction work plan carries CAP §107 as one national line held at headquarters (FY2024: $1,500,000), so there's no public per-project, per-year spending series. The DRSAA 2025 supplemental has a separate CAP work plan (as of 14 March 2025).
- **Public project-level evidence is scattered:**
  - district public notices and port pages for §107 studies, e.g. Portland District's feasibility reports for the **Port of Newport Commercial Marina** (Yaquina Bay) and **Charleston Marina** (Coos County), both §107;
  - Community Project Funding / CDS items for named CAP projects in FY2022+ explanatory statements (T2.4's channel: flag only);
  - DIS, where a §107 project includes dredging (work class "New Work - Construction Dredging"; 37 Pacific new-work records FY2000–26, not yet split by authority);
  - USAspending contracts (design and construction contracts name the project).
- **Not found:** a USACE ArcGIS map of CAP projects (the map linked from the 2025 §107 fact sheet is a district-boundary locator, not a project list). CRS (IF12635) notes there's little public data on CAP demand or accomplishments.
- **Recommendation:** treat §107 as a **presence indicator** (harbor had a §107 study or project in year t, from notices and the sources above) until the FOIA (SPL, SPN, NWP, NWS) returns spending; don't put §107 dollars into the appropriated-channel total from public sources.

## 8. Caveats

- Nothing here has been downloaded into data/raw/; all counts come from reading the sources in a browser on 2026-12-03 and will change if USACE edits records.
- DIS name matching used simple keyword patterns; counts are indicative only.
