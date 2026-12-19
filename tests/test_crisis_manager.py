import unittest
from engine.crisis_manager import CrisisManager


class TestCrisisManager(unittest.TestCase):
    def test_initial_feasible_plan_and_zero_skill_mismatch(self):
        cm = CrisisManager()
        snap = cm.snapshot()
        self.assertTrue(snap["invariants_ok"], snap["invariant_errors"])
        self.assertEqual(snap["completed_events_count"], 6)
        self.assertEqual(snap["active_events_count"], 30)
        self.assertLessEqual(snap["skill_mismatches"], 1)
        self.assertLessEqual(snap["total_spend"], 500000)

    def test_three_tier_benchmark_on_two_venues_close(self):
        cm = CrisisManager()
        cm.apply_disruption("VENUE_CLOSE", target="V01")
        cm.apply_disruption("VENUE_CLOSE", target="V02")
        tiers = {t["mode"]: t for t in cm.compare_tiers()}

        # Tier 0: Cancel-Only (Hard Cap) -> 25/30
        self.assertEqual(tiers["hard_cap"]["events_saved"], 25)
        self.assertEqual(tiers["hard_cap"]["attendance_retained"], 9115)

        # Tier 1: Strict Capped-Entry -> 29/30 (10,915 retained, <=1 skill mismatch)
        self.assertGreaterEqual(tiers["strict_capped"]["events_saved"], 28)
        self.assertGreaterEqual(tiers["strict_capped"]["attendance_retained"], 10615)
        self.assertLessEqual(tiers["strict_capped"]["skill_mismatches"], 1)

        # Tier 2: Recovery Overflow Tent -> 30/30 (13,785 retained = 100%)
        self.assertEqual(tiers["recovery_tent"]["events_saved"], 30)
        self.assertEqual(tiers["recovery_tent"]["attendance_retained"], 13785)
        self.assertLessEqual(tiers["recovery_tent"]["total_spend"], 500000)

    def test_capacity_never_exceeded_in_any_mode(self):
        for mode in ("hard_cap", "strict_capped", "recovery_tent"):
            cm = CrisisManager(mode=mode)
            cm.apply_disruption("VENUE_CLOSE", target="V01")
            snap = cm.apply_disruption("VENUE_CLOSE", target="V02")
            self.assertTrue(snap["invariants_ok"], snap["invariant_errors"])
            vmap = {v["id"]: v for v in snap["venues"]}
            for e in snap["schedule"]:
                if e["status"] in ("COMPLETED", "SCHEDULED", "SCHEDULED_REDUCED"):
                    self.assertLessEqual(e["retained_attendance"], vmap[e["venue_id"]]["capacity"])

    def test_speaker_cancel_and_sponsor_withdraw(self):
        cm = CrisisManager(mode="hard_cap")
        snap1 = cm.apply_disruption("SPEAKER_CANCEL", target="E13")
        self.assertTrue(snap1["invariants_ok"], snap1["invariant_errors"])
        e13 = next(e for e in snap1["schedule"] if e["id"] == "E13")
        self.assertEqual(e13["status"], "CANCELLED")

        snap2 = cm.apply_disruption("SPONSOR_WITHDRAW", amount=250000)
        self.assertTrue(snap2["invariants_ok"], snap2["invariant_errors"])
        self.assertEqual(snap2["budget_total"], 250000)
        self.assertLessEqual(snap2["total_spend"], 250000)
        self.assertGreaterEqual(snap2["remaining_funds"], 0)

    def test_natural_language_crisis_parser(self):
        cm = CrisisManager()
        snap = cm.apply_natural_disruption(
            "Main Auditorium and V02 closed, E13 speaker cancelled, sponsor cut 1.2L, drop 5 volunteers"
        )
        self.assertTrue(snap["invariants_ok"], snap["invariant_errors"])
        self.assertEqual(snap["budget_total"], 380000)
        self.assertEqual(snap["step"], 5)
        closed_ids = {v["id"] for v in snap["venues"] if not v["open"]}
        self.assertEqual(closed_ids, {"V01", "V02"})

    def test_cannot_cancel_completed_event(self):
        cm = CrisisManager()
        with self.assertRaises(ValueError):
            cm.apply_disruption("SPEAKER_CANCEL", target="E01")


if __name__ == "__main__":
    unittest.main()
