# The Crisis Manager — Klymb Vibe Code Hackathon (Problem 3)

**Team:** `S73KW6` (Solo)  
**Live Demo:** `https://lekh.dev/crisis-manager/`

## Overview
A deterministic constraint-satisfaction & disruption-repair planner for a **5,000-attendee college festival** across **10 venues**, **30 events**, **50 volunteers**, and a **₹5,00,000 INR budget**.

## Benchmark (Close `V01 + V02`)
All modes strictly enforce `retained_attendance <= venue.capacity` (capped-entry uses `SCHEDULED_REDUCED` with `min_viable_fraction = 0.35`, never exceeding room capacity; cancelled venue setup fees are modeled as 100% refundable). Figures below are **best found** by our deterministic priority-dominant solver:

| Tier | Events Saved | ≥50% Retained | Attendance Retained | Spend | Remaining | Unassigned Vols |
|---|---|---|---|---|---|---|
| **Tier 0 (`hard_cap`)** | `25 / 30` | `25 / 30` | `9,115` (`66.1%`) | `₹3,01,000` | `₹1,99,000` | `1` |
| **Tier 1 (`strict_capped`, Default)** | **`30 / 30`** | **`26 / 30`** | **`11,215` (`81.4%`)** | `₹4,04,000` | `₹96,000` | **`0`** |
| **Tier 2 (`recovery_tent`, `V11` @ ₹15k/slot)** | **`30 / 30`** | **`30 / 30`** | **`13,785` (`100.0%`)** | `₹4,55,000` | `₹45,000` | **`0`** |

- **Priority-Dominance Design Decision:** Within each priority tier, events are ordered by `(-priority, -expected_attendance, id)` so `P10` headliners (`E25` 1,150 pax, `E13` 900 pax) always claim scarce large rooms (`V07` 800 cap) ahead of `P9`/`P8` events.
- **Tent Rent Trade-Off (`₹25,000` safety reserve):** Tier 2 rescues `30/30` at `100%` attendance up to `₹19,000/slot` (`₹4,75,000` spent, `₹25,000` reserve intact); at `₹20,000/slot` it drops to `29/30`.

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
