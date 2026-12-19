import hashlib
import json
import unittest
from engine.crisis_manager import CrisisManager, Event, Venue, Volunteer


class TestCrisisManager(unittest.TestCase):
    def test_initial_feasible_plan_and_zero_unassigned(self):
        cm = CrisisManager()
        snap = cm.snapshot()
        self.assertTrue(snap["invariants_ok"], snap["invariant_errors"])
        self.assertEqual(snap["completed_events_count"], 6)
        self.assertEqual(snap["active_events_count"], 30)
        self.assertEqual(snap["events_saved_50pct"], 30)
        self.assertLessEqual(snap["skill_mismatches"], 1)
        self.assertLessEqual(snap["total_spend"], 500000)

    def test_priority_dominance_and_three_tier_benchmark(self):
        cm = CrisisManager()
        cm.apply_disruption("VENUE_CLOSE", target="V01")
        snap = cm.apply_disruption("VENUE_CLOSE", target="V02")

        # Both P10 events (E25 and E13) must be saved in Tier 1
        by_id = {e["id"]: e for e in snap["schedule"]}
        self.assertNotEqual(by_id["E25"]["status"], "CANCELLED")
        self.assertNotEqual(by_id["E13"]["status"], "CANCELLED")
        self.assertEqual(by_id["E25"]["venue_id"], "V07")

        # No cancelled event may outrank any saved event when feasible
        cancelled_prios = [e["priority"] for e in snap["schedule"] if e["status"] == "CANCELLED"]
        reduced_prios = [e["priority"] for e in snap["schedule"] if e["status"] == "SCHEDULED_REDUCED"]
        if cancelled_prios and reduced_prios:
            self.assertLessEqual(max(cancelled_prios), min(reduced_prios))

        tiers = {t["mode"]: t for t in cm.compare_tiers()}
        self.assertEqual(tiers["hard_cap"]["events_saved"], 25)
        self.assertEqual(tiers["hard_cap"]["attendance_retained"], 9115)
        self.assertEqual(tiers["strict_capped"]["events_saved"], 30)
        self.assertEqual(tiers["strict_capped"]["events_saved_50pct"], 26)
        self.assertEqual(tiers["strict_capped"]["attendance_retained"], 11215)
        self.assertEqual(tiers["recovery_tent"]["events_saved"], 30)
        self.assertEqual(tiers["recovery_tent"]["events_saved_50pct"], 30)
        self.assertEqual(tiers["recovery_tent"]["attendance_retained"], 13785)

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
                if e["status"] == "SCHEDULED_REDUCED":
                    self.assertGreaterEqual(e["retained_attendance"], 0.35 * e["expected_attendance"])

    def test_tier_monotonicity_across_tent_rents(self):
        cm_base = CrisisManager(mode="strict_capped")
        cm_base.apply_disruption("VENUE_CLOSE", target="V01")
        cm_base.apply_disruption("VENUE_CLOSE", target="V02")
        tiers = {t["mode"]: t for t in cm_base.compare_tiers()}
        self.assertLessEqual(
            (tiers["hard_cap"]["events_saved"], tiers["hard_cap"]["attendance_retained"]),
            (tiers["strict_capped"]["events_saved"], tiers["strict_capped"]["attendance_retained"]),
        )
        self.assertLessEqual(
            (tiers["strict_capped"]["events_saved"], tiers["strict_capped"]["attendance_retained"]),
            (tiers["recovery_tent"]["events_saved"], tiers["recovery_tent"]["attendance_retained"]),
        )
        for row in cm_base.tent_tradeoff_curve():
            self.assertGreaterEqual(
                (row["events_saved"], row["attendance_retained"]),
                (tiers["strict_capped"]["events_saved"], tiers["strict_capped"]["attendance_retained"]),
            )

    def test_determinism_sha256_hash(self):
        def run_digest():
            cm = CrisisManager(mode="strict_capped")
            cm.apply_disruption("VENUE_CLOSE", target="V01")
            cm.apply_disruption("VENUE_CLOSE", target="V02")
            snap = cm.apply_disruption("SPONSOR_WITHDRAW", amount=50000)
            payload = json.dumps(snap, sort_keys=True).encode("utf-8")
            return hashlib.sha256(payload).hexdigest()

        self.assertEqual(run_digest(), run_digest())

    def test_cascading_disruption_on_moved_and_capped_event(self):
        cm = CrisisManager(mode="strict_capped")
        cm.apply_disruption("VENUE_CLOSE", target="V01")
        cm.apply_disruption("VENUE_CLOSE", target="V02")
        # E24 was moved to V03 S3; cancel E24 and then cancel capped E13
        s1 = cm.apply_disruption("SPEAKER_CANCEL", target="E24")
        self.assertTrue(s1["invariants_ok"], s1["invariant_errors"])
        s2 = cm.apply_disruption("SPEAKER_CANCEL", target="E13")
        self.assertTrue(s2["invariants_ok"], s2["invariant_errors"])
        by_id = {e["id"]: e for e in s2["schedule"]}
        self.assertEqual(by_id["E24"]["status"], "CANCELLED")
        self.assertEqual(by_id["E13"]["status"], "CANCELLED")

    def test_exact_budget_equality_boundary(self):
        cfg = {
            "festival_name": "Boundary Test",
            "target_attendees": 100,
            "budget_total": 10000,
            "venues": [Venue("V1", "Room 1", 100, 2000), Venue("V2", "Room 2", 100, 2000)],
            "volunteers": [Volunteer(f"VOL-{i}", f"V{i}", "tech", [0]) for i in range(4)],
            "events": [
                Event("E1", "Event 1", 10, 50, 3000, 2, "tech", 0),
                Event("E2", "Event 2", 9, 50, 3000, 2, "tech", 0),
            ],
        }
        # Total needed = (3000+2000) + (3000+2000) = 10000 exact
        cm_exact = CrisisManager(config=cfg, mode="hard_cap")
        snap_exact = cm_exact.snapshot()
        self.assertEqual(snap_exact["active_events_count"], 2)
        self.assertEqual(snap_exact["total_spend"], 10000)
        self.assertEqual(snap_exact["remaining_funds"], 0)

        # Reduce budget by 1 -> only 1 event can fit
        snap_short = cm_exact.apply_disruption("SPONSOR_WITHDRAW", amount=1)
        self.assertEqual(snap_short["active_events_count"], 1)
        self.assertLessEqual(snap_short["total_spend"], 9999)

    def test_tier2_reserve_and_tent_tradeoff_curve(self):
        cm = CrisisManager(mode="recovery_tent", tent_cost=15000, reserve_inr=25000)
        cm.apply_disruption("VENUE_CLOSE", target="V01")
        snap = cm.apply_disruption("VENUE_CLOSE", target="V02")
        self.assertTrue(snap["invariants_ok"], snap["invariant_errors"])
        self.assertGreaterEqual(snap["remaining_funds"], 25000)

        curve = {r["tent_rent_per_slot"]: r for r in cm.tent_tradeoff_curve()}
        self.assertTrue(curve[15000]["fits_with_reserve"])
        self.assertTrue(curve[19000]["fits_with_reserve"])
        self.assertEqual(curve[19000]["remaining_funds"], 25000)
        # Partial-tent fallback keeps 30/30 saved even at 20k and 25k rent while honoring >=25k reserve
        self.assertEqual(curve[20000]["events_saved"], 30)
        self.assertEqual(curve[20000]["attendance_retained"], 13415)
        self.assertGreaterEqual(curve[20000]["remaining_funds"], 25000)
        self.assertEqual(curve[25000]["events_saved"], 30)
        self.assertEqual(curve[25000]["attendance_retained"], 12915)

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

    def test_venue_reopen_duplicate_and_zero_budget_partial_plan(self):
        cm = CrisisManager(mode="strict_capped")
        cm.apply_disruption("VENUE_CLOSE", target="V01")
        # Duplicate close is idempotent
        s_dup = cm.apply_disruption("VENUE_CLOSE", target="V01")
        self.assertTrue(s_dup["invariants_ok"])
        # Reopening V01 restores capacity
        s_reopen = cm.apply_disruption("VENUE_REOPEN", target="V01")
        self.assertTrue(s_reopen["invariants_ok"])
        self.assertEqual(s_reopen["attendance_saved"], 13785)
        # Severe budget collapse (90k left, 82.5k already spent on COMPLETED events)
        s_tight = cm.apply_disruption("SPONSOR_WITHDRAW", amount=410000)
        self.assertTrue(s_tight["invariants_ok"], s_tight["invariant_errors"])
        self.assertLessEqual(s_tight["total_spend"], 90000)

    def test_random_disruption_sequence_stress(self):
        import random
        rng = random.Random(42)
        for _ in range(5):
            cm = CrisisManager(mode="strict_capped")
            for _step in range(rng.randint(3, 7)):
                choice = rng.choice(["VENUE_CLOSE", "SPEAKER_CANCEL", "SPONSOR_WITHDRAW", "VOLUNTEER_DROP"])
                if choice == "VENUE_CLOSE":
                    open_v = [v["id"] for v in cm.snapshot()["venues"] if v["open"]]
                    if open_v:
                        snap = cm.apply_disruption("VENUE_CLOSE", target=rng.choice(open_v))
                        self.assertTrue(snap["invariants_ok"], snap["invariant_errors"])
                elif choice == "SPEAKER_CANCEL":
                    sched = [e["id"] for e in cm.snapshot()["schedule"] if e["status"] in ("SCHEDULED", "SCHEDULED_REDUCED")]
                    if sched:
                        snap = cm.apply_disruption("SPEAKER_CANCEL", target=rng.choice(sched))
                        self.assertTrue(snap["invariants_ok"], snap["invariant_errors"])
                elif choice == "SPONSOR_WITHDRAW":
                    snap = cm.apply_disruption("SPONSOR_WITHDRAW", amount=rng.choice([10000, 25000, 50000]))
                    self.assertTrue(snap["invariants_ok"], snap["invariant_errors"])
                else:
                    snap = cm.apply_disruption("VOLUNTEER_DROP", amount=rng.randint(1, 4))
                    self.assertTrue(snap["invariants_ok"], snap["invariant_errors"])

    def test_web_ui_constants_and_parity(self):
        import pathlib
        root = pathlib.Path(__file__).resolve().parents[1]
        solver_js = root.joinpath("web/src/solver/crisisManager.js").read_text()
        app_jsx = root.joinpath("web/src/App.jsx").read_text()
        self.assertIn("MIN_VIABLE_FRAC = 0.35", solver_js)
        self.assertIn("TENT_CAP = 1200", solver_js)
        self.assertIn("TENT_COST = 15000", solver_js)
        self.assertIn("maxTentSlots", solver_js)
        self.assertIn("tent-curve-body", app_jsx)

    def test_order_independence_v01_v02_at_default_floor(self):
        def metrics(cm):
            s = cm.snapshot()
            return (s["active_events_count"], s["events_saved_50pct"], s["attendance_saved"], s["total_spend"], s["skill_mismatches"])

        c1 = CrisisManager(mode="strict_capped")
        c1.apply_disruption("VENUE_CLOSE", "V01")
        c1.apply_disruption("VENUE_CLOSE", "V02")

        c2 = CrisisManager(mode="strict_capped")
        c2.apply_disruption("VENUE_CLOSE", "V02")
        c2.apply_disruption("VENUE_CLOSE", "V01")

        c3 = CrisisManager(mode="strict_capped")
        c3.apply_natural_disruption("V01 and V02 closed")

        self.assertEqual(metrics(c1), (30, 26, 11215, 404000, 1))
        self.assertEqual(metrics(c1), metrics(c2))
        self.assertEqual(metrics(c1), metrics(c3))


if __name__ == "__main__":
    unittest.main()
