# ncrf_awards.csv: notes (T2.2c, 2026-12-05)

Hand-built from the NFWF National Coastal Resilience Fund grant slates (every slate since the fund began in 2018; PDFs in `data/raw/nfwf_ncrf/2026-12-05/`, manifest rows `nfwf_ncrf_slate`). One row per grant tagged CA, OR or WA in the slate, including multistate grants that list one of them (1 row, The Nature Conservancy, full amount kept; Pacific share not stated).

## How the rows were built
- Text extracted with `pdftotext` (reading order); each `Grantee:` block was read with the title above it and the `Grant Amount` / `Matching Funds` lines below it. Pacific grants per slate equal the count of Pacific state tags in that slate's text (checked), and every row has an amount.
- `fy`: the NFWF announcement date mapped to the federal fiscal year (October–December roll forward, as `harborfund.config.fiscal_year`). Dates: slate text or file name; 2018 from NFWF's 2018-11-09 press release; 2020 month only (file path `2020-11`).
- `nfwf_amount_nominal`: NFWF award as printed (nominal). `match_nominal`: grantee match as printed.
- `county_fips` left blank: slates give the state only, and the site is named in the title.

## Harbor assignment (site rule)
- `harbor_id` = `none` for all 89 rows: every project is nature-based restoration, design or planning at a wetland, river, dune, estuary or shoreline site, none at a harbor facility. Closest calls, all `none`: Commencement Bay master plan (City of Tacoma; bay-wide plan, not a Port of Tacoma facility); Lower Quillayute River and Thunder Field (Quileute Tribe, near La Push but not the marina); Hobuck Beach (Makah Tribe); Graveyard Spit, Willapa Bay (WSDOT / Ecology); Humboldt Bay plans.
- `owner_name_candidate`: crosswalk harbor whose owner or parent government has the recipient's name. **Review candidates only, never an automatic assignment** (NFWF slates carry no UEI; settled matching rule). 9 rows: Tulalip, Swinomish, Lummi, City of Oceanside (2; parent_government of CA-oceanside), City of San Diego (owner of CA-mission-bay), Quileute Tribe (2; WA-la-push), Makah Tribe (WA-neah-bay). Found by exact core-name match plus a manual pass for tribal name variants.

## In coverage
`agency_lists` → `data/processed/agency_lists/ncrf_awards.csv`; `coverage` kinds `ncrf_site` (site-rule assignment; broad, not strict) and `ncrf_name` (name candidate; review queue only, not broad or strict). With every `harbor_id` = `none`, NCRF adds no broad candidate in run 5.

## Pacific totals by federal FY (NFWF dollars, nominal)
| FY | grants | NFWF $ |
|---|---|---|
| 2019 | 7 | 4,337,539 |
| 2020 | 7 | 4,368,043 |
| 2021 | 6 | 3,209,584 |
| 2022 | 9 | 6,405,584 |
| 2023 | 17 | 33,590,000 |
| 2024 | 20 | 45,530,100 |
| 2025 | 14 | 15,599,900 |
| 2026 | 9 | 11,414,600 |
| all | 89 | 124,455,350 |

The August 2022 slate (8 grants) has no Pacific grant.
