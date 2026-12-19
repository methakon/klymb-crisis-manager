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
