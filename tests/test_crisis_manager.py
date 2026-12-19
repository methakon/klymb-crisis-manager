import unittest
from engine.crisis_manager import CrisisManager


class TestCrisisManager(unittest.TestCase):
    def test_initial_feasible_plan(self):
        cm = CrisisManager()
        snap = cm.snapshot()
        self.assertTrue(snap["invariants_ok"], snap["invariant_errors"])
        self.assertEqual(snap["completed_events_count"], 6)
        self.assertGreaterEqual(snap["active_events_count"], 24)
        self.assertLessEqual(snap["total_spend"], 500000)
        self.assertEqual(snap["budget_total"], 500000)

    def test_two_venues_close_preserves_completed_and_repacks(self):
        cm = CrisisManager()
        initial_completed = {
            e["id"]: (e["slot"], e["venue_id"])
            for e in cm.snapshot()["schedule"]
            if e["status"] == "COMPLETED"
        }
        cm.apply_disruption("VENUE_CLOSE", target="V01")
        snap = cm.apply_disruption("VENUE_CLOSE", target="V02")

        self.assertTrue(snap["invariants_ok"], snap["invariant_errors"])
        # COMPLETED events must never move
        after_completed = {
            e["id"]: (e["slot"], e["venue_id"])
            for e in snap["schedule"]
            if e["status"] == "COMPLETED"
        }
        self.assertEqual(initial_completed, after_completed)
        # Upcoming events must not be in closed V01 or V02
        for e in snap["schedule"]:
            if e["status"] == "SCHEDULED":
                self.assertNotIn(e["venue_id"], ("V01", "V02"))
        self.assertGreater(len(snap["change_log"]), 0)

    def test_speaker_cancel_and_sponsor_withdraw(self):
        cm = CrisisManager()
        snap1 = cm.apply_disruption("SPEAKER_CANCEL", target="E13")
        self.assertTrue(snap1["invariants_ok"], snap1["invariant_errors"])
        e13 = next(e for e in snap1["schedule"] if e["id"] == "E13")
        self.assertEqual(e13["status"], "CANCELLED")

        snap2 = cm.apply_disruption("SPONSOR_WITHDRAW", amount=250000)
        self.assertTrue(snap2["invariants_ok"], snap2["invariant_errors"])
        self.assertEqual(snap2["budget_total"], 250000)
        self.assertLessEqual(snap2["total_spend"], 250000)
        self.assertGreaterEqual(snap2["remaining_funds"], 0)

    def test_cannot_cancel_completed_event(self):
        cm = CrisisManager()
        with self.assertRaises(ValueError):
            cm.apply_disruption("SPEAKER_CANCEL", target="E01")


if __name__ == "__main__":
    unittest.main()
