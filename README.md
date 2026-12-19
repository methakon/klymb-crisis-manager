# The Crisis Manager — Klymb Vibe Code Hackathon (Problem 3)

**Team:** `S73KW6` (Solo)  
**Live Demo:** `https://lekh.dev/crisis-manager/`

## Overview
A deterministic constraint-satisfaction & disruption-repair planner for a **5,000-attendee college festival** across **10 venues**, **30 events**, **50 volunteers**, and a **₹5,00,000 INR budget**.

## Recovery Policy Tiers & Benchmark (Close `V01 + V02`)
All modes strictly enforce `retained_attendance <= venue.capacity` (registration is capped at room capacity in `SCHEDULED_REDUCED` mode so no room ever exceeds its physical limit; venue setup fees of cancelled events are treated as 100% refundable):

| Tier | Description | Events Saved | Attendance Retained | Spend | Remaining |
|---|---|---|---|---|---|
| **Tier 0 (`hard_cap`)** | Cancel-Only (no new venues, full capacity only) | `25 / 30` | `9,115` (`66.1%`) | `₹3,01,000` | `₹1,99,000` |
| **Tier 1 (`strict_capped`, Default)** | No new venues; lossless swaps + capped-entry (`>= 35%` floor) | **`29 / 30`** | **`10,915` (`79.2%`)** | `₹3,76,000` | `₹1,24,000` |
| **Tier 2 (`recovery_tent`)** | Emergency Overflow Marquee `V11` (`1,200` cap @ `₹15,000/slot`) | **`30 / 30`** | **`13,785` (`100.0%`)** | `₹4,55,000` | `₹45,000` |

### Hard Invariants Enforced on Every Step
1. **Completed Events Immutable:** Events marked `COMPLETED` never move or cancel.
2. **Venue Capacity & Exclusivity:** No two events share a `(slot, venue)`, and `retained_attendance <= venue.capacity` in every mode.
3. **Volunteer Shift & Skill Allocation:** Each volunteer is only assigned to slots they are available for, never double-booked, with `skill_mismatches` tracked explicitly.
4. **Strict Budget Cap:** `total_spend <= budget_total` at all times.
5. **Explainable Change Log:** Every disruption produces a structured diff (`MOVED`, `REDUCED`, `CANCELLED`) with budget delta and attendance impact.

## Running Locally & Tests
```bash
python3 -m unittest -v tests/test_crisis_manager.py
```
