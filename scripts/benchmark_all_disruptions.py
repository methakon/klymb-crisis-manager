"""Benchmark all disruption types in Tier 1 (strict_capped) mode."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from engine.crisis_manager import CrisisManager


SCENARIOS = [
    ("Baseline (No Disruption)", []),
    ("Two Venues Close (V01 + V02)", [("VENUE_CLOSE", "V01", 0), ("VENUE_CLOSE", "V02", 0)]),
    ("Speaker Cancel (E13)", [("SPEAKER_CANCEL", "E13", 0)]),
    ("Sponsor Withdraw (₹1,20,000)", [("SPONSOR_WITHDRAW", "", 120000)]),
    ("Volunteer Drop (15 Staff)", [("VOLUNTEER_DROP", "", 15)]),
    (
        "Full Compound Crisis",
        [
            ("VENUE_CLOSE", "V01", 0),
            ("VENUE_CLOSE", "V02", 0),
            ("SPEAKER_CANCEL", "E13", 0),
            ("SPONSOR_WITHDRAW", "", 120000),
            ("VOLUNTEER_DROP", "", 8),
        ],
    ),
]


def run_benchmark():
    print("| Scenario | Saved | ≥50% | Attendance | Spend | ₹/Attendee | Venue Util | Vol Shifts (avg±std) | Idle Vols | Skill MM | Touched |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for name, ops in SCENARIOS:
        cm = CrisisManager(mode="strict_capped")
        snap = cm.snapshot()
        for kind, target, amt in ops:
            snap = cm.apply_disruption(kind, target=target, amount=amt)
        assert snap["invariants_ok"], f"{name} invariant errors: {snap['invariant_errors']}"
        print(
            f"| {name} | {snap['active_events_count']}/30 | {snap['events_saved_50pct']}/30 | "
            f"{snap['attendance_saved']:,} | ₹{snap['total_spend']:,} | ₹{snap['cost_per_retained_attendee']} | "
            f"{snap['avg_venue_utilization_pct']}% | {snap['avg_shifts_per_volunteer']}±{snap['std_shifts_per_volunteer']} | "
            f"{snap['unassigned_volunteers_count']} | {snap['skill_mismatches']} | {snap['events_touched']}/24 |"
        )


if __name__ == "__main__":
    run_benchmark()
