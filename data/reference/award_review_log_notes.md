# award_review_log.csv: notes (T2.2 part 2, chat 2, 2026-12-06)

Hand review of the **run 5** review queue (`2b2426b`, 2026-12-05T22:54:02Z; review_queue.csv staged from the Mac's run, sha256 `0cbda6762aadb69b…`), under the Gate 1 workflow and the site rule. One row per queue pair (harbor × award; `pair_id` = 0-based row number in review_queue.csv), plus one row `E1` for the Eureka override assignment, which has no queue pair at CA-humboldt-bay. 194 rows; 165 awards; 193 queue pairs.

## Columns
| Column | Meaning |
|---|---|
| `pair_id` | Row number in run 5's review_queue.csv (0-based); `E1` = Eureka override |
| `harbor_id`, `core`, `award_id`, `award_source`, `program_id`, `kind`, `match_type`, `fy`, `amount_nominal`, `big_tier`, `recipient_name` | Copied from review_queue.csv |
| `amount_basis` | BIG only, from processed fws_big_awards.csv: `usaspending_obligation`, `usaspending_subaward` or `fws_list` (FWS list amount used because USAspending has no positive obligation; 2026-12-05 amount rule) |
| `assigned_amount_nominal` | Dollars this pair puts on the harbor if assigned (0 otherwise). F10AP00755 carries a **provisional** equal split (0.5 each to CA-redondo-beach and CA-santa-barbara) pending the user's split rule |
| `action` | `assign` / `unassign` / `hold` (decision left to the user; not in assigned totals) |
| `reason_code` | See below |
| `entry_gate` | Government-wide and parent pairs: what let the pair past the 2026-12-03 rule. `keyword` = harbor keyword hit; `city` = place of performance in the harbor's city or ZIP; `facility` = a facility in harbor_facilities.csv / fws_big_facilities.csv; `none` = county agreement only. Recorded for other kinds too, for information |
| `note`, `evidence` | Reason in one line; sources used beyond the queue text |
| `batch`, `reviewer`, `review_date` | Review batch (B1 government-wide; B2 entity, keyword-only and entity-fail; B3 BIG; B4 NCRF), reviewer, date |

## Reason codes (fixed list from the chat-2 kickoff, plus one added code)
- `assign_site`: the work is at a facility inside the harbor under the site rule (inventory names a complex or bay → any facility in it; names a marina or terminal → that facility only).
- `unassign_outside_site`: the work is at a named place outside the harbor (another port, another marina, another city's facility).
- `unassign_not_harbor_work`: the pair passed the entry gate (keyword or place), but the work is not harbor work (plans, RLFs, roads, utilities, training, restoration).
- `unassign_county_only`: government-wide or parent match with no keyword hit and no place of performance at the harbor; county agreement alone (2026-12-03 rule).
- `owner_nonharbor`: an award to the harbor's own owner (port district, harbor department, city harbor owner) for a facility or purpose outside the harbor, or port-wide. **Feeds T2.7** (owners' non-harbor awards). Port-wide planning grants (Clean Ports planning) are put here because they are not at the named facility.
- `passthrough_dropped`: not used. No pair in run 5 is a pass-through whose prime is counted (the LBCT LLC subaward of POLB PIDP is not in the queue; the NWSA T46 subaward's prime is not counted, so it is `unassign_outside_site`).
- `duplicate`: not used. No award × harbor pair appears twice; the processed BIG file has no duplicated award (see the handoff on the 57 → 64 rows).
- **`hold_user` (added code):** the review cannot decide without a rule from the user (mixed-site award needing a dollar split, or a facility the record doesn't state). The pair stays out of assigned and unassigned totals until the user decides; the decision then replaces this code.

## Entry rule for government-wide and parent matches
Kept as the 2026-12-03 decision states it: a keyword hit, or a place of performance at the harbor (address, city/ZIP or a listed facility). Read literally, "city" lets most city- and tribe-wide awards past the gate (24 of 42 pairs entered on `city`), so the substance check (site rule) did the filtering: of 35 pairs past the gate, 12 were assigned.

## Timing
Review minutes were taken from wall-clock timestamps per batch (UTC, device clock), not per award; per-award minutes below are batch means.
| Batch | Awards | Start–end (UTC) | Minutes | Min/award |
|---|---|---|---|---|
| B1 government-wide | 42 | 16:47:43–16:49:09 | 1.4 | 0.03 |
| B2 entity / keyword / entity-fail | 84 | 16:49:09–~16:52 | ~2.9 | ~0.03 |
| B3 BIG + B4 NCRF | 39 | ~16:52–16:54:54 | ~2.9 | ~0.07 |
| **all** | **165** | | **~7.2** | **~0.04** |

**These are an AI reviewer's times and do not replace T1.3's 0.85 person-minute estimate.** They exclude the web lookups' share of human reading time, and a person reads award text far more slowly. A usable human figure comes from the second reviewer's `reviewer_minutes` column on the blind sheet (30 awards).

## Second reviewer
Sample drawn after the review: 30 awards (max of 30 and 15% × 165 = 25), stratified by program × match type (23 strata; at least one award per stratum, the rest proportional by largest remainder; seed 20261206). Small strata are over-represented, so agreement should also be reported weighted by stratum size. Blind sheet: data/review/T2.2_second_reviewer_blind_sheet.csv (37 pair rows for 30 awards; award text, place of performance, the harbor's inventory name and facility list; no first-review label). The sample list and allocation are in data/review/T2.2_second_reviewer_sample.json. **Agreement and Cohen's kappa: pending the user's sheet.**
