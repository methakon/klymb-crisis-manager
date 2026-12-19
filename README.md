# The Crisis Manager — Klymb Vibe Code Hackathon (Problem 3)

**Team:** `S73KW6` (Solo)  
**Live Demo:** `https://lekh.dev/crisis-manager/`

## Overview
A deterministic constraint-satisfaction & disruption-repair planner for a **5,000-attendee college festival** across **10 venues**, **30 events**, **50 volunteers**, and a **₹5,00,000 INR budget**.

### Hard Invariants Enforced on Every Step
1. **Completed Events Immutable:** Events marked `COMPLETED` never move or cancel.
2. **Venue Capacity & Exclusivity:** No two events share a `(slot, venue)`, and `venue.capacity >= event.expected_attendance`.
3. **Volunteer Shift & Skill Allocation:** Each volunteer is only assigned to slots they are available for, never double-booked in the same slot, with skill-first matching.
4. **Strict Budget Cap:** `total_spend <= budget_total` at all times, dynamically repacking by priority and attendance-per-rupee when sponsors withdraw funds.
5. **Explainable Change Log:** Every disruption produces a structured diff (`MOVED`, `CANCELLED`) with budget delta and attendance impact.

## Running Locally & Tests
```bash
python3 -m unittest -v tests/test_crisis_manager.py
```
