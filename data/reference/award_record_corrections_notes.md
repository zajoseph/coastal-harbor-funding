# award_record_corrections.csv

Documented corrections to **fields of source award records** (USAspending), applied by
`harborfund.ingest.usaspending process` to the raw rows right after reading them and
before any derived column (county GEOIDs, keyword flags, program classification) is
computed. Raw files on disk are never edited. Decision: 2026-12-01 (T2.2 chat 1
proposal, approved by PM chat 3).

This table corrects *what a record says*. It does **not** assign awards to harbors:
that is `award_harbor_overrides.csv`.

## Columns
| Column | Meaning |
| --- | --- |
| `award_id` | FAIN (`award_id_fain` in prime files; `prime_award_fain` in subaward files) |
| `field` | Logical field: `description`, `pop_city`, `pop_county_name`, `pop_county_fips`, `pop_zip`, `pop_code` (mapped to raw columns in `CORRECTION_FIELDS`), or a raw column name |
| `old_value` | Guard: the correction applies only to rows whose current value **starts with** this text (case-insensitive). Rows failing the guard are left alone and counted in `process_log.json` → `record_corrections` |
| `new_value` | Replacement value |
| `source` | Primary source for the new value |
| `date` | Date the row was added |
| `notes` | Why |

Subaward rows get only `description` corrections (the prime's base description they carry).

## Corrections log
| Date | Award | Field(s) | Change | Source |
| --- | --- | --- | --- | --- |
| 2026-12-01 | 693JF72444079 (Coquille FY2025 PIDP, $7,729,650) | description | Port of Grays Harbor Terminal 4 text → Ko'Kwel Wharf text | USAspending modification 1 of the same award (2025-09-11); MARAD FY2023 PIDP fact sheet |
| 2026-12-01 | 693JF72444068 (NWSA Husky Terminal FY2025 PIDP, $54,233,330) | pop city/county/FIPS/ZIP/code | Aberdeen, Grays Harbor (53027) → Tacoma, Pierce (53053); ZIP and code blanked | MARAD FY2023 PIDP fact sheet (Tacoma); award text |
| 2026-12-01 | 077907724 (Port Townsend FY2022 EAA, $7,031,300) | description | Port of Port Angeles MTIP text → Point Hudson breakwater replacement | EDA press release 2022-05-10 |

Effect on the 2026-12-01 pull (process_log): Husky moves from Grays Harbor to Pierce
County (out of WA-westport/Grays Harbor candidate sets; into Pierce, where WA-add-tacoma
sits). The Coquille and Port Townsend keyword flags are unchanged (PIDP is flagged as a
port program; the Port Townsend text matched "waterfront" before and "breakwater" now),
but the text a reviewer sees is now right.
