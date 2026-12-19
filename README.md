# The Crisis Manager — Klymb Vibe Code Hackathon (Problem 3)

**Team:** `S73KW6` (Solo)  
**Live Demo:** `https://lekh.dev/crisis-manager/`

## Overview
A deterministic constraint-satisfaction & disruption-repair planner for a **5,000-attendee college festival** across **10 venues**, **30 events**, **50 volunteers**, and a **₹5,00,000 INR budget**.

## Benchmark (Close `V01 + V02`)
All modes strictly enforce `retained_attendance <= venue.capacity` (capped-entry uses `SCHEDULED_REDUCED` with `min_viable_fraction = 0.35`, verified on every reduced event: `E25` 69.6%, `E13` 38.9%, `E20` 36.8%, `E27` 36.6%, `E08` 35.3%; cancelled venue setup fees are modeled as 100% refundable). Figures below are **best found** by our deterministic priority-dominant heuristic solver (not a CP-SAT optimality proof):

| Tier | Events Saved | ≥50% Retained | Attendance Retained | Spend | Remaining | Unassigned Vols |
|---|---|---|---|---|---|---|
| **Tier 0 (`hard_cap`)** | `25 / 30` | `25 / 30` | `9,115` (`66.1%`) | `₹3,01,000` | `₹1,99,000` | `1` |
| **Tier 1 (`strict_capped`, Default)** | **`30 / 30`** | **`26 / 30`** | **`11,215` (`81.4%`)** | `₹4,04,000` | `₹96,000` | **`0`** |
| **Tier 2 (`recovery_tent`, `V11` @ ₹15k/slot)** | **`30 / 30`** | **`30 / 30`** | **`13,785` (`100.0%`)** | `₹4,55,000` | `₹45,000` | **`0`** |

- **What the Tent Buys (`₹19.84 / extra attendee`):** Since Tier 1 already rescues `30/30` events at `11,215` attendees (`81.4%`), Tier 2 (`V11` @ `₹15,000/slot`) spends an extra `₹51,000` (`₹4,55,000 − ₹4,04,000`) to restore `+2,570` attendees (`13,785`, `100%`) and lift `≥50%`-retained events from `26/30` to `30/30` (~`₹20` per recovered attendee).
- **Partial-Tent Monotonicity (`₹25,000` safety reserve):** Tier 2 searches `max_tent_slots = 5..0` and never returns fewer events or attendees than Tier 1. Full 5-slot tent holds `100%` (`13,785`) up to `₹19,000/slot` (`₹25,000` reserve intact); at `₹20,000/slot` it uses 4 tent slots (`30/30` saved, `13,415` pax, `₹34,000` left); at `₹25,000/slot` it uses 3 tent slots (`30/30` saved, `12,915` pax, `₹34,000` left).

## Klymb Scoring Rubric Mapping
- **Completed Events (`30 pts`):** `COMPLETED` events are locked immutable; Tier 1 saves `30/30` (`26/30` at ≥50% attendance) via lossless relocation (`E24` `V07 S4 -> V03 S3`) + capped-entry.
- **Budget Efficiency (`20 pts`):** Hard `total_spend <= budget_total` cap with `₹25,000` reserve option and tent-rent trade-off curve.
- **Resource Allocation (`20 pts`):** Skill-first, load-balanced assignment across all 50 volunteers (`0` unassigned in Tier 1 & 2) with explicit `skill_mismatches` tracking.
- **Adapting to Disruptions (`20 pts`):** Live `VENUE_CLOSE`, `SPEAKER_CANCEL`, `SPONSOR_WITHDRAW`, `VOLUNTEER_DROP`, and natural-language crisis parsing + 3-tier side-by-side benchmark.
- **Consistency (`10 pts`):** Deterministic SHA-256 identical outputs across runs, verified by 9 unit tests (`tests/test_crisis_manager.py`).

## Running Tests
```bash
python3 -m unittest -v tests/test_crisis_manager.py
```

## All-Disruptions Benchmark (Tier 1 `strict_capped`)
Generated via `python3 scripts/benchmark_all_disruptions.py`:

| Scenario | Saved | ≥50% | Attendance | Spend | ₹/Attendee | Venue Util | Vol Shifts (avg±std) | Idle Vols | Skill MM | Touched |
|---|---|---|---|---|---|---|---|---|---|---|
| Baseline (No Disruption) | 30/30 | 30/30 | 13,785 | ₹432,000 | ₹31.34 | 89.6% | 1.62±0.52 | 0 | 1 | 0/24 |
| Two Venues Close (V01 + V02) | 30/30 | 26/30 | 11,215 | ₹404,000 | ₹36.02 | 92.7% | 1.62±0.63 | 0 | 1 | 7/24 |
| Speaker Cancel (E13) | 29/30 | 29/30 | 12,885 | ₹409,000 | ₹31.74 | 89.6% | 1.56±0.54 | 0 | 1 | 1/24 |
| Sponsor Withdraw (₹1,20,000) | 23/30 | 23/30 | 12,195 | ₹378,000 | ₹31.0 | 90.9% | 1.34±0.68 | 6 | 1 | 7/24 |
| Volunteer Drop (15 Staff) | 30/30 | 30/30 | 13,785 | ₹433,500 | ₹31.45 | 88.8% | 2.31±0.67 | 0 | 1 | 5/24 |
| Full Compound Crisis | 28/30 | 26/30 | 10,615 | ₹370,000 | ₹34.86 | 92.1% | 1.76±0.48 | 0 | 1 | 7/24 |

## Floor Sensitivity (`Close V01 + V02`, Tier 1 `strict_capped`)
Because `E08` (`300/850 = 35.3%`) and `E27` (`300/820 = 36.6%`) sit just above the **`0.35` default floor**, raising the floor changes which events survive `step 1` (`V01` close) and `step 2` (`V02` close):

| Floor (`min_viable_fraction`) | Events Saved | ≥50% Retained | Attendance Retained | Spend | Notes |
|---|---|---|---|---|---|
| **`0.35` (Default)** | **`30 / 30`** | `26 / 30` | `11,215` | `₹4,04,000` | `E25` in `V07 S4`, `E13` in `V05 S2`, `E20` in `V05 S4`, `E08` in `V04 S1`, `E27` in `V04 S5` |
| **`0.40`** | `28 / 30` | `26 / 30` | `10,615` | `₹3,57,000` | `E25` cancelled at `step 1` (`V01` close); `E13` takes `V07 S4` (`₹11k` cheaper than `E25`) |
| **`0.50`** | `26 / 30` | `26 / 30` | `9,915` | `₹3,20,000` | Only `E13` reinstated (`800/900` = `88.9%` in `V07 S4`) |

## Limitations & Assumptions
- **Refundable venue setup fees:** Cancelled events release 100% of their venue setup fee; non-refundable deposits would reduce remaining headroom.
- **Overflow Tent (`V11`) & `₹25,000` Reserve:** `V11` is opt-in (`strict_capped` uses only the 10 original venues with `reserve_inr = 0`); the `₹25,000` safety reserve applies to Tier 2 (`recovery_tent`). At `₹20k/slot` (`4` tent slots = `₹80k` + `E27` in `V03` = `₹6k`) and `₹25k/slot` (`3` tent slots = `₹75k` + `E27` in `V03` = `₹6k` + `E08` in `V05` = `₹5k`), non-tent/tent venue additions total `₹86,000` in both cases (`₹3,80,000 + ₹86,000 = ₹4,66,000` total spend; `13,415` vs `12,915` retained).
- **Data Limitation (`skill_mismatches = 1`):** The 6 `COMPLETED` `S1` events require `8 tech` volunteers (`E02: 3 + E03: 3 + E06: 2`) while only `7 tech` volunteers are available in `S1`, so no plan can reduce `skill_mismatches` below `1` (`0` new mismatches are added by Tier 0/1 disruptions).
- **Order-Independence:** At the `0.35` default floor, `V01 → V02`, `V02 → V01`, and batch closure all produce the exact same result (`30/30` saved, `11,215` pax, `₹4,04,000`). At floors above `0.35`, results depend on the order in which closures arrive because previously cancelled events are not reconsidered.
- **Heuristic vs. MILP/CP-SAT:** Solutions are deterministic **best found** via priority-dominant packing + 1-swap relocation + partial-tent search, not a proven CP-SAT optimum.
