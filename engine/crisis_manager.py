"""The Crisis Manager — Dynamic College Festival Scheduler & Disruption Repair Engine.

Models a 5,000-attendee college festival across 10 venues, 30 events, 50 volunteers,
and a ₹5,00,000 INR budget. Supports three transparent recovery tiers:
  - hard_cap:       Plain cancellation when attendance > open venue capacity.
  - strict_capped:  (Default) No new venues; allows capped-entry (SCHEDULED_REDUCED)
                    above min_viable_fraction=0.35 + lossless slot/venue swaps.
  - recovery_tent:  Enables Emergency Overflow Tent V11 (cap=1200, ₹15,000/slot)
                    paid from remaining budget while keeping a safety reserve.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field, asdict
import re
from typing import Any, Dict, List, Optional, Set, Tuple


SLOTS = [
    "S1 (09:00-11:00)",
    "S2 (11:30-13:30)",
    "S3 (14:00-16:00)",
    "S4 (16:30-18:30)",
    "S5 (19:00-21:00)",
]

TENT_VENUE_ID = "V11"
DEFAULT_TENT_CAPACITY = 1200
DEFAULT_TENT_COST = 15000


@dataclass
class Venue:
    id: str
    name: str
    capacity: int
    cost: int
    open: bool = True
    is_overflow: bool = False


@dataclass
class Volunteer:
    id: str
    name: str
    skill: str
    available_slots: List[int]


@dataclass
class Event:
    id: str
    title: str
    priority: int  # 1 (low) to 10 (flagship)
    expected_attendance: int
    cost: int
    required_volunteers: int
    required_skill: str
    preferred_slot: int
    status: str = "UPCOMING"  # COMPLETED | SCHEDULED | SCHEDULED_REDUCED | UPCOMING | CANCELLED
    slot: Optional[int] = None
    venue_id: Optional[str] = None
    volunteer_ids: List[str] = field(default_factory=list)
    retained_attendance: int = 0
    skill_mismatches: int = 0


@dataclass
class ChangeLogEntry:
    step: int
    disruption: str
    event_id: str
    event_title: str
    action: str  # MOVED | REDUCED | CANCELLED | RESCUED
    detail: str
    budget_delta: int = 0
    attendance_impact: int = 0


def build_default_festival() -> Dict[str, Any]:
    """Create the canonical 5000-attendee, 50-volunteer, 10-venue, 30-event, ₹5L festival."""
    venues = [
        Venue("V01", "Main Auditorium", 1200, 12000),
        Venue("V02", "Open Air Amphitheatre", 1000, 10000),
        Venue("V03", "Innovation Hall", 450, 6000),
        Venue("V04", "CS Seminar Complex", 300, 4000),
        Venue("V05", "Robotics Arena", 350, 5000),
        Venue("V06", "Fine Arts Pavilion", 250, 3000),
        Venue("V07", "Sports Quad", 800, 7000),
        Venue("V08", "Lecture Theatre A", 200, 2000),
        Venue("V09", "Lecture Theatre B", 200, 2000),
        Venue("V10", "Media & Gaming Lab", 180, 2500),
    ]

    skills = ["stage", "av", "tech", "crowd", "logistics"]
    volunteers: List[Volunteer] = []
    for i in range(1, 51):
        skill = skills[(i - 1) % len(skills)]
        if i % 3 == 0:
            avail = [0, 1, 2, 3]
        elif i % 3 == 1:
            avail = [1, 2, 3, 4]
        else:
            avail = [0, 1, 3, 4]
        volunteers.append(Volunteer(f"VOL-{i:02d}", f"Volunteer {i:02d}", skill, avail))

    raw_events = [
        ("E01", "Opening Keynote & Lamp Lighting", 10, 950, 14000, 4, "stage", 0, "COMPLETED"),
        ("E02", "AI Hackathon Kickoff", 9, 400, 9000, 3, "tech", 0, "COMPLETED"),
        ("E03", "RoboWars Qualifiers", 8, 320, 11000, 3, "tech", 0, "COMPLETED"),
        ("E04", "Campus Treasure Hunt", 6, 600, 5000, 3, "crowd", 0, "COMPLETED"),
        ("E05", "Digital Art Exhibition", 5, 180, 4000, 2, "logistics", 0, "COMPLETED"),
        ("E06", "Competitive Coding Sprint", 8, 220, 6000, 2, "tech", 0, "COMPLETED"),
        ("E07", "LLM Systems Workshop", 9, 280, 8000, 2, "tech", 1, "UPCOMING"),
        ("E08", "Battle of Bands Prelims", 9, 850, 14000, 4, "av", 1, "UPCOMING"),
        ("E09", "Startup Pitch Finale", 10, 420, 11000, 3, "stage", 1, "UPCOMING"),
        ("E10", "Drone Racing Heats", 8, 700, 10000, 3, "crowd", 1, "UPCOMING"),
        ("E11", "Cybersecurity CTF", 8, 170, 6000, 2, "tech", 1, "UPCOMING"),
        ("E12", "Street Theatre Showcase", 7, 230, 4500, 2, "stage", 1, "UPCOMING"),
        ("E13", "Industry CTO Fireside", 10, 900, 13000, 3, "av", 2, "UPCOMING"),
        ("E14", "Autonomous Rover Finals", 9, 340, 11000, 3, "tech", 2, "UPCOMING"),
        ("E15", "Designathon Critique", 7, 260, 6000, 2, "logistics", 2, "UPCOMING"),
        ("E16", "Esports Valorant Semis", 8, 175, 7000, 2, "av", 2, "UPCOMING"),
        ("E17", "Parliamentary Debate", 6, 180, 3500, 2, "stage", 2, "UPCOMING"),
        ("E18", "3x3 Basketball Cup", 7, 650, 6500, 3, "crowd", 2, "UPCOMING"),
        ("E19", "Product Case Finals", 8, 380, 8500, 2, "logistics", 3, "UPCOMING"),
        ("E20", "Dance Crew Championship", 9, 950, 15000, 4, "stage", 3, "UPCOMING"),
        ("E21", "Quantum Computing Talk", 7, 190, 5000, 2, "av", 3, "UPCOMING"),
        ("E22", "FinTech Quant Challenge", 8, 240, 6500, 2, "tech", 3, "UPCOMING"),
        ("E23", "Photography Walk & Jury", 5, 160, 3000, 2, "logistics", 3, "UPCOMING"),
        ("E24", "Acoustic Unplugged Jam", 6, 400, 5500, 2, "av", 3, "UPCOMING"),
        ("E25", "Pro-Nite Headliner Concert", 10, 1150, 24000, 5, "crowd", 4, "UPCOMING"),
        ("E26", "Hackathon Grand Demo Day", 10, 430, 10000, 3, "tech", 4, "UPCOMING"),
        ("E27", "Fashion & Cosplay Gala", 8, 820, 13000, 4, "stage", 4, "UPCOMING"),
        ("E28", "Stand-Up Comedy Night", 9, 750, 12000, 3, "av", 4, "UPCOMING"),
        ("E29", "Closing Awards Ceremony", 9, 320, 7000, 2, "stage", 4, "UPCOMING"),
        ("E30", "Midnight Stargazing & Lo-Fi", 5, 170, 3500, 2, "logistics", 4, "UPCOMING"),
    ]
    events = [Event(*e) for e in raw_events]
    return {
        "festival_name": "Klymb Tech & Cultural Fest",
        "target_attendees": 5000,
        "budget_total": 500000,
        "venues": venues,
        "volunteers": volunteers,
        "events": events,
    }


class CrisisManager:
    """Stateful constraint-satisfaction and disruption-repair festival planner."""

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        mode: str = "strict_capped",
        min_viable_fraction: float = 0.35,
        tent_capacity: int = DEFAULT_TENT_CAPACITY,
        tent_cost: int = DEFAULT_TENT_COST,
        reserve_inr: int = 0,
    ):
        cfg = deepcopy(config) if config else build_default_festival()
        self.festival_name: str = cfg["festival_name"]
        self.target_attendees: int = cfg["target_attendees"]
        self.budget_total: int = cfg["budget_total"]
        self.mode: str = mode  # hard_cap | strict_capped | recovery_tent
        self.min_viable_fraction: float = min_viable_fraction
        self.tent_capacity: int = tent_capacity
        self.tent_cost: int = tent_cost
        self.reserve_inr: int = reserve_inr
        self.venues: Dict[str, Venue] = {v.id: v for v in cfg["venues"]}
        self.volunteers: Dict[str, Volunteer] = {v.id: v for v in cfg["volunteers"]}
        self.events: Dict[str, Event] = {e.id: e for e in cfg["events"]}
        self.step_count: int = 0
        self.disruption_history: List[Tuple[str, str, int]] = []
        self.change_log: List[ChangeLogEntry] = []
        self._build_initial_plan()
        self.baseline = self._summary_metrics()

    def _summary_metrics(self) -> Dict[str, int]:
        active = [e for e in self.events.values() if e.status in ("COMPLETED", "SCHEDULED", "SCHEDULED_REDUCED")]
        spend = sum(self._event_total_cost(e, self.venues[e.venue_id]) for e in active if e.venue_id)
        assigned = {vid for e in active for vid in e.volunteer_ids}
        return {
            "active_events": len(active),
            "attendance": sum(e.retained_attendance for e in active),
            "spend": spend,
            "budget_total": self.budget_total,
            "assigned_volunteers": len(assigned),
        }

    def _event_total_cost(self, event: Event, venue: Venue) -> int:
        return event.cost + venue.cost

    def _find_volunteers(
        self,
        slot: int,
        count: int,
        preferred_skill: str,
        busy_volunteers: Dict[int, Set[str]],
        volunteer_load: Dict[str, int],
        strict_skill: bool = False,
    ) -> Optional[Tuple[List[str], int]]:
        busy = busy_volunteers.setdefault(slot, set())
        candidates = [
            v for v in self.volunteers.values()
            if slot in v.available_slots and v.id not in busy
            and (not strict_skill or v.skill == preferred_skill)
        ]
        candidates.sort(key=lambda v: (0 if v.skill == preferred_skill else 1, volunteer_load.get(v.id, 0), v.id))
        if len(candidates) < count:
            return None
        chosen = candidates[:count]
        mismatches = sum(1 for v in chosen if v.skill != preferred_skill)
        return [v.id for v in chosen], mismatches

    def _ensure_tent_state(self) -> None:
        if self.mode == "recovery_tent":
            if TENT_VENUE_ID not in self.venues:
                self.venues[TENT_VENUE_ID] = Venue(
                    TENT_VENUE_ID,
                    "Emergency Overflow Marquee",
                    self.tent_capacity,
                    self.tent_cost,
                    open=True,
                    is_overflow=True,
                )
            else:
                self.venues[TENT_VENUE_ID].open = True
                self.venues[TENT_VENUE_ID].capacity = self.tent_capacity
                self.venues[TENT_VENUE_ID].cost = self.tent_cost
        else:
            if TENT_VENUE_ID in self.venues:
                self.venues[TENT_VENUE_ID].open = False

    def _build_initial_plan(self) -> None:
        self._reoptimize(disruption_label="INITIAL_PLAN", cancelled_ids=set())

    def _reoptimize(self, disruption_label: str, cancelled_ids: Set[str]) -> None:
        if self.mode != "recovery_tent":
            self._reoptimize_once(disruption_label, cancelled_ids, max_tent_slots=0)
            return

        # Partial-tent & strict monotonicity search: try max_tent_slots = 5..0
        # and pick the plan maximizing (events_saved, attendance_retained) so Tier 2
        # is never worse than Tier 1 (strict_capped) at any tent rent.
        saved_log_len = len(self.change_log)
        best_score = None
        best_state = None
        snapshot_before = (
            deepcopy(self.venues),
            deepcopy(self.volunteers),
            deepcopy(self.events),
        )
        for cap_slots in (5, 4, 3, 2, 1, 0):
            self.venues, self.volunteers, self.events = deepcopy(snapshot_before)
            self.change_log = self.change_log[:saved_log_len]
            self._reoptimize_once(disruption_label, cancelled_ids, max_tent_slots=cap_slots)
            act = [e for e in self.events.values() if e.status in ("COMPLETED", "SCHEDULED", "SCHEDULED_REDUCED")]
            sc = (len(act), sum(e.retained_attendance for e in act))
            if best_score is None or sc > best_score:
                best_score = sc
                best_state = (deepcopy(self.venues), deepcopy(self.volunteers), deepcopy(self.events), deepcopy(self.change_log))
        self.venues, self.volunteers, self.events, self.change_log = best_state

    def _reoptimize_once(self, disruption_label: str, cancelled_ids: Set[str], max_tent_slots: int = 5) -> None:
        self._ensure_tent_state()
        if self.mode == "recovery_tent" and TENT_VENUE_ID in self.venues and max_tent_slots == 0:
            self.venues[TENT_VENUE_ID].open = False
        previous_state = {
            eid: (e.status, e.slot, e.venue_id, e.retained_attendance)
            for eid, e in self.events.items()
        }

        used_slots: Dict[Tuple[int, str], str] = {}
        busy_volunteers: Dict[int, Set[str]] = {s: set() for s in range(len(SLOTS))}
        volunteer_load: Dict[str, int] = {vid: 0 for vid in self.volunteers}
        fixed_spend = 0

        # 1. Lock COMPLETED events first (never modified)
        for ev in sorted(self.events.values(), key=lambda x: x.id):
            if ev.status == "COMPLETED":
                if ev.slot is None:
                    ev.slot = ev.preferred_slot
                if ev.venue_id is None:
                    fit = sorted(
                        [v for v in self.venues.values() if not v.is_overflow and v.capacity >= ev.expected_attendance and (ev.slot, v.id) not in used_slots],
                        key=lambda v: (v.capacity, v.cost),
                    )
                    ev.venue_id = fit[0].id
                ev.retained_attendance = min(ev.expected_attendance, self.venues[ev.venue_id].capacity)
                used_slots[(ev.slot, ev.venue_id)] = ev.id
                if not ev.volunteer_ids:
                    found = self._find_volunteers(ev.slot, ev.required_volunteers, ev.required_skill, busy_volunteers, volunteer_load)
                    if found:
                        ev.volunteer_ids, ev.skill_mismatches = found
                else:
                    ev.skill_mismatches = sum(1 for vid in ev.volunteer_ids if self.volunteers[vid].skill != ev.required_skill)
                busy_volunteers[ev.slot].update(ev.volunteer_ids)
                for vid in ev.volunteer_ids:
                    volunteer_load[vid] = volunteer_load.get(vid, 0) + 1
                fixed_spend += self._event_total_cost(ev, self.venues[ev.venue_id])

        # 2. Prepare upcoming events
        upcoming: List[Event] = []
        for ev in self.events.values():
            if ev.status == "COMPLETED":
                continue
            if ev.id in cancelled_ids or ev.status == "CANCELLED":
                ev.status = "CANCELLED"
                ev.slot = None
                ev.venue_id = None
                ev.volunteer_ids = []
                ev.retained_attendance = 0
                ev.skill_mismatches = 0
                continue
            ev.status = "UPCOMING"
            ev.slot = None
            ev.venue_id = None
            ev.volunteer_ids = []
            ev.retained_attendance = 0
            ev.skill_mismatches = 0
            upcoming.append(ev)

        upcoming.sort(key=lambda e: (-e.priority, -e.expected_attendance, -(e.expected_attendance / max(1, e.cost)), e.id))
        spend = fixed_spend
        spend_cap = max(0, self.budget_total - (self.reserve_inr if self.step_count > 0 else 0))
        open_venues = [v for v in self.venues.values() if v.open]
        allow_capped = self.mode in ("strict_capped", "recovery_tent")

        def assign_event(ev: Event, slot: int, venue: Venue, vols: List[str], mismatches: int) -> None:
            nonlocal spend
            ret = min(ev.expected_attendance, venue.capacity)
            ev.status = "SCHEDULED" if ret == ev.expected_attendance else "SCHEDULED_REDUCED"
            ev.slot = slot
            ev.venue_id = venue.id
            ev.volunteer_ids = vols
            ev.retained_attendance = ret
            ev.skill_mismatches = mismatches
            used_slots[(slot, venue.id)] = ev.id
            busy_volunteers[slot].update(vols)
            for vid in vols:
                volunteer_load[vid] = volunteer_load.get(vid, 0) + 1
            spend += self._event_total_cost(ev, venue)

        def tent_slots_used() -> int:
            return sum(1 for (_, vid) in used_slots if vid == TENT_VENUE_ID)

        def venue_allowed(v: Venue) -> bool:
            return (not v.is_overflow) or (tent_slots_used() < max_tent_slots)

        def unassign_event(ev: Event) -> Tuple[int, Venue, List[str], int]:
            nonlocal spend
            s, vid, vols, mm = ev.slot, ev.venue_id, list(ev.volunteer_ids), ev.skill_mismatches
            venue = self.venues[vid]
            del used_slots[(s, vid)]
            busy_volunteers[s].difference_update(vols)
            for v in vols:
                volunteer_load[v] -= 1
            spend -= self._event_total_cost(ev, venue)
            ev.status = "UPCOMING"
            ev.slot = None
            ev.venue_id = None
            ev.volunteer_ids = []
            ev.retained_attendance = 0
            ev.skill_mismatches = 0
            return s, venue, vols, mm

        def try_place_full(
            ev: Event,
            require_zero_mismatch: bool = True,
            forbidden: Optional[Tuple[int, str]] = None,
        ) -> bool:
            slot_order = sorted(range(len(SLOTS)), key=lambda s: (abs(s - ev.preferred_slot), s))
            for s in slot_order:
                found = self._find_volunteers(s, ev.required_volunteers, ev.required_skill, busy_volunteers, volunteer_load, strict_skill=require_zero_mismatch)
                if not found:
                    continue
                vols, mm = found
                candidates = sorted(
                    [
                        v for v in open_venues
                        if venue_allowed(v)
                        and v.capacity >= ev.expected_attendance
                        and (s, v.id) not in used_slots
                        and (forbidden is None or (s, v.id) != forbidden)
                        and spend + self._event_total_cost(ev, v) <= spend_cap
                    ],
                    key=lambda v: (1 if v.is_overflow else 0, v.capacity - ev.expected_attendance, v.cost),
                )
                if candidates:
                    assign_event(ev, s, candidates[0], vols, mm)
                    return True
            return False

        # Pass A: Place full-capacity events (strict skill first, fallback second)
        unplaced: List[Event] = []
        for ev in upcoming:
            if not try_place_full(ev, require_zero_mismatch=True):
                if not try_place_full(ev, require_zero_mismatch=False):
                    unplaced.append(ev)

        # Pass B (strict_capped / recovery_tent): Try lossless relocation of a smaller occupant
        # to free a larger venue (e.g. moving E24 400 pax from V07 S4 -> V03 S3 so E25 fits V07 S4),
        # then place remaining unplaced events in best viable venue (>= min_viable_fraction).
        if allow_capped and unplaced:
            still_unplaced: List[Event] = []
            for ev in unplaced:
                best_choice = None  # (score, slot, venue, vols, mm, relocate_occ_tuple)
                for s in range(len(SLOTS)):
                    found = self._find_volunteers(s, ev.required_volunteers, ev.required_skill, busy_volunteers, volunteer_load, strict_skill=True)
                    if not found:
                        found = self._find_volunteers(s, ev.required_volunteers, ev.required_skill, busy_volunteers, volunteer_load, strict_skill=False)
                    if not found:
                        continue
                    vols, mm = found

                    # Option 1: Directly into a free venue meeting min_viable_fraction
                    for v in open_venues:
                        if not venue_allowed(v) or (s, v.id) in used_slots:
                            continue
                        ret = min(ev.expected_attendance, v.capacity)
                        if ret < self.min_viable_fraction * ev.expected_attendance:
                            continue
                        if spend + self._event_total_cost(ev, v) > spend_cap:
                            continue
                        score = (ret, -mm, -abs(s - ev.preferred_slot), -v.cost)
                        if best_choice is None or score > best_choice[0]:
                            best_choice = (score, s, v, vols, mm, None)

                    # Option 2: Relocate a lower-priority occupant out of a larger venue at slot s
                    for v in open_venues:
                        if (s, v.id) not in used_slots:
                            continue
                        occ = self.events[used_slots[(s, v.id)]]
                        if occ.status == "COMPLETED" or occ.priority >= ev.priority:
                            continue
                        ret = min(ev.expected_attendance, v.capacity)
                        if ret < self.min_viable_fraction * ev.expected_attendance:
                            continue
                        # Check if occ can relocate cleanly into another free slot/venue
                        old_s, old_v, old_vols, old_mm = unassign_event(occ)
                        relocated = try_place_full(occ, require_zero_mismatch=True, forbidden=(s, v.id))
                        if relocated:
                            # Re-check volunteers & budget for ev in (s, v)
                            found2 = self._find_volunteers(s, ev.required_volunteers, ev.required_skill, busy_volunteers, volunteer_load, strict_skill=True)
                            if not found2:
                                found2 = self._find_volunteers(s, ev.required_volunteers, ev.required_skill, busy_volunteers, volunteer_load, strict_skill=False)
                            if found2 and spend + self._event_total_cost(ev, v) <= spend_cap:
                                vols2, mm2 = found2
                                score = (ret, -mm2, -abs(s - ev.preferred_slot), -v.cost)
                                if best_choice is None or score > best_choice[0]:
                                    best_choice = (score, s, v, vols2, mm2, (occ.id, occ.slot, occ.venue_id))
                            unassign_event(occ)
                        # Restore occ to original spot
                        assign_event(occ, old_s, old_v, old_vols, old_mm)

                if best_choice is not None:
                    _, s, v, vols, mm, reloc = best_choice
                    if reloc is not None:
                        occ = self.events[reloc[0]]
                        unassign_event(occ)
                        try_place_full(occ, require_zero_mismatch=True, forbidden=(s, v.id))
                        found2 = self._find_volunteers(s, ev.required_volunteers, ev.required_skill, busy_volunteers, volunteer_load, strict_skill=True)
                        if not found2:
                            found2 = self._find_volunteers(s, ev.required_volunteers, ev.required_skill, busy_volunteers, volunteer_load, strict_skill=False)
                        vols, mm = found2
                    assign_event(ev, s, v, vols, mm)
                else:
                    still_unplaced.append(ev)
            unplaced = still_unplaced

        for ev in unplaced:
            ev.status = "CANCELLED"
            ev.slot = None
            ev.venue_id = None
            ev.volunteer_ids = []
            ev.retained_attendance = 0
            ev.skill_mismatches = 0

        if self.step_count > 0:
            for eid in sorted(self.events.keys()):
                ev = self.events[eid]
                old_status, old_slot, old_venue, old_ret = previous_state[eid]
                if old_status == "COMPLETED":
                    continue
                if old_status != ev.status or old_slot != ev.slot or old_venue != ev.venue_id:
                    old_cost = (ev.cost + self.venues[old_venue].cost) if old_venue else 0
                    new_cost = (ev.cost + self.venues[ev.venue_id].cost) if ev.venue_id else 0
                    if ev.status == "CANCELLED" and old_status != "CANCELLED":
                        action = "CANCELLED"
                        detail = f"Removed from {SLOTS[old_slot] if old_slot is not None else 'unassigned'} / {old_venue or '-'} ({disruption_label})"
                    elif ev.status == "SCHEDULED_REDUCED":
                        action = "REDUCED"
                        detail = f"Capped at {ev.retained_attendance}/{ev.expected_attendance} in {SLOTS[ev.slot]} ({ev.venue_id})"
                    elif ev.status == "SCHEDULED" and old_status in ("SCHEDULED", "SCHEDULED_REDUCED"):
                        action = "MOVED"
                        detail = f"{SLOTS[old_slot]} ({old_venue}) -> {SLOTS[ev.slot]} ({ev.venue_id})"
                    else:
                        action = ev.status
                        detail = f"Placed in {SLOTS[ev.slot]} ({ev.venue_id})"
                    self.change_log.append(
                        ChangeLogEntry(
                            step=self.step_count,
                            disruption=disruption_label,
                            event_id=ev.id,
                            event_title=ev.title,
                            action=action,
                            detail=detail,
                            budget_delta=new_cost - old_cost,
                            attendance_impact=ev.retained_attendance - old_ret,
                        )
                    )

    def set_mode(self, mode: str) -> Dict[str, Any]:
        if mode not in ("hard_cap", "strict_capped", "recovery_tent"):
            raise ValueError(f"Unsupported mode: {mode}")
        self.mode = mode
        self._reoptimize(disruption_label=f"MODE:{mode}", cancelled_ids=set())
        return self.snapshot()

    def parse_natural_disruptions(self, text: str) -> List[Tuple[str, str, int]]:
        ops: List[Tuple[str, str, int]] = []
        lower = text.lower()
        for vid, v in self.venues.items():
            if v.is_overflow:
                continue
            if re.search(rf"\b{re.escape(vid.lower())}\b", lower) or v.name.lower() in lower:
                if any(w in lower for w in ("close", "closed", "flood", "shut", "unavailable", "down")):
                    ops.append(("VENUE_CLOSE", vid, 0))
        for eid, e in self.events.items():
            if re.search(rf"\b{re.escape(eid.lower())}\b", lower) or e.title.lower() in lower:
                if any(w in lower for w in ("cancel", "drop", "sick", "unavailable", "pull")):
                    ops.append(("SPEAKER_CANCEL", eid, 0))
        for m in re.finditer(r"(?:sponsor|withdraw|cut|budget|pull\w*)\D{0,20}(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(lakh|lac|l|k)?", lower):
            raw_num = float(m.group(1).replace(",", ""))
            unit = m.group(2) or ""
            amt = int(raw_num * 100000) if unit in ("lakh", "lac", "l") else (int(raw_num * 1000) if unit == "k" else int(raw_num))
            if amt > 0:
                ops.append(("SPONSOR_WITHDRAW", "", amt))
        vm = re.search(r"(\d+)\s+volunteer", lower)
        if vm and any(w in lower for w in ("drop", "lost", "leave", "absent", "sick", "unavailable")):
            ops.append(("VOLUNTEER_DROP", "", int(vm.group(1))))
        return ops

    def apply_natural_disruption(self, text: str) -> Dict[str, Any]:
        ops = self.parse_natural_disruptions(text)
        if not ops:
            raise ValueError("Could not detect a venue closure, speaker cancellation, sponsor cut, or volunteer drop.")
        snap = self.snapshot()
        for kind, target, amount in ops:
            snap = self.apply_disruption(kind, target=target, amount=amount)
        return snap

    def apply_disruption(self, kind: str, target: str = "", amount: int = 0) -> Dict[str, Any]:
        self.step_count += 1
        kind = kind.upper().strip()
        cancelled: Set[str] = set()
        label = f"{kind}:{target or amount}"

        if kind == "VENUE_CLOSE":
            if target not in self.venues:
                raise ValueError(f"Unknown venue: {target}")
            self.venues[target].open = False
        elif kind == "VENUE_REOPEN":
            if target not in self.venues:
                raise ValueError(f"Unknown venue: {target}")
            self.venues[target].open = True
        elif kind == "SPEAKER_CANCEL":
            if target not in self.events:
                raise ValueError(f"Unknown event: {target}")
            if self.events[target].status == "COMPLETED":
                raise ValueError(f"Cannot cancel already COMPLETED event: {target}")
            cancelled.add(target)
        elif kind == "SPONSOR_WITHDRAW":
            if amount <= 0:
                raise ValueError("Sponsor withdrawal amount must be positive")
            self.budget_total = max(0, self.budget_total - amount)
        elif kind == "VOLUNTEER_DROP":
            drop_n = max(1, amount or 1)
            completed_vols = {
                vid for ev in self.events.values() if ev.status == "COMPLETED" for vid in ev.volunteer_ids
            }
            droppable = [vid for vid in sorted(self.volunteers.keys(), reverse=True) if vid not in completed_vols]
            for vid in droppable[:drop_n]:
                del self.volunteers[vid]
        else:
            raise ValueError(f"Unsupported disruption kind: {kind}")

        self.disruption_history.append((kind, target, amount))
        self._reoptimize(disruption_label=label, cancelled_ids=cancelled)
        return self.snapshot()

    def tent_tradeoff_curve(self, rents: Optional[List[int]] = None, reserve_inr: int = 25000) -> List[Dict[str, Any]]:
        """Evaluate Tier 2 (Overflow Tent V11) across tent rent/slot rates with safety reserve."""
        rent_list = rents or [5000, 10000, 15000, 19000, 20000, 25000]
        curve = []
        for rent in rent_list:
            sim = CrisisManager(
                mode="recovery_tent",
                min_viable_fraction=self.min_viable_fraction,
                tent_capacity=self.tent_capacity,
                tent_cost=rent,
                reserve_inr=reserve_inr,
            )
            for kind, target, amount in self.disruption_history:
                sim.apply_disruption(kind, target=target, amount=amount)
            s = sim.snapshot()
            curve.append({
                "tent_rent_per_slot": rent,
                "reserve_inr": reserve_inr,
                "events_saved": s["active_events_count"],
                "events_saved_50pct": s["events_saved_50pct"],
                "attendance_retained": s["attendance_saved"],
                "total_spend": s["total_spend"],
                "remaining_funds": s["remaining_funds"],
                "fits_with_reserve": s["active_events_count"] == len(sim.events) and s["remaining_funds"] >= reserve_inr,
            })
        return curve

    def compare_tiers(self) -> List[Dict[str, Any]]:
        """Evaluate the current disruption sequence across all 3 tiers side-by-side."""
        rows = []
        labels = [
            ("hard_cap", "Tier 0: Cancel-Only (Hard Cap)"),
            ("strict_capped", "Tier 1: Strict Capped-Entry"),
            ("recovery_tent", "Tier 2: Recovery Overflow Tent"),
        ]
        for m, title in labels:
            sim = CrisisManager(mode=m, min_viable_fraction=self.min_viable_fraction, tent_capacity=self.tent_capacity, tent_cost=self.tent_cost, reserve_inr=self.reserve_inr)
            for kind, target, amount in self.disruption_history:
                sim.apply_disruption(kind, target=target, amount=amount)
            s = sim.snapshot()
            rows.append({
                "mode": m,
                "label": title,
                "events_saved": s["active_events_count"],
                "events_saved_50pct": s["events_saved_50pct"],
                "total_events": len(sim.events),
                "attendance_retained": s["attendance_saved"],
                "total_spend": s["total_spend"],
                "remaining_funds": s["remaining_funds"],
                "skill_mismatches": s["skill_mismatches"],
                "unassigned_volunteers": s["unassigned_volunteers_count"],
            })
        return rows

    def verify_invariants(self) -> List[str]:
        errors: List[str] = []
        seen_room_slots: Set[Tuple[int, str]] = set()
        seen_vol_slots: Set[Tuple[int, str]] = set()
        total_spend = 0

        for ev in self.events.values():
            if ev.status in ("COMPLETED", "SCHEDULED", "SCHEDULED_REDUCED"):
                if ev.slot is None or ev.venue_id is None:
                    errors.append(f"{ev.id} missing slot or venue")
                    continue
                venue = self.venues[ev.venue_id]
                if ev.status != "COMPLETED" and not venue.open:
                    errors.append(f"{ev.id} scheduled in closed venue {venue.id}")
                if ev.retained_attendance > venue.capacity:
                    errors.append(f"{ev.id} retained {ev.retained_attendance} > {venue.id} capacity {venue.capacity}")
                if ev.status == "SCHEDULED" and venue.capacity < ev.expected_attendance:
                    errors.append(f"{ev.id} full attendance {ev.expected_attendance} > {venue.id} capacity {venue.capacity}")
                if (ev.slot, ev.venue_id) in seen_room_slots:
                    errors.append(f"Double-booked venue {ev.venue_id} in slot {ev.slot}")
                seen_room_slots.add((ev.slot, ev.venue_id))

                if len(ev.volunteer_ids) < ev.required_volunteers:
                    errors.append(f"{ev.id} understaffed: {len(ev.volunteer_ids)}/{ev.required_volunteers}")
                for vid in ev.volunteer_ids:
                    if vid not in self.volunteers:
                        errors.append(f"{ev.id} references missing volunteer {vid}")
                        continue
                    if ev.slot not in self.volunteers[vid].available_slots:
                        errors.append(f"{ev.id} volunteer {vid} unavailable in slot {ev.slot}")
                    if (ev.slot, vid) in seen_vol_slots:
                        errors.append(f"Double-booked volunteer {vid} in slot {ev.slot}")
                    seen_vol_slots.add((ev.slot, vid))

                total_spend += self._event_total_cost(ev, venue)

        if total_spend > self.budget_total:
            errors.append(f"Budget exceeded: {total_spend} > {self.budget_total}")
        return errors

    def snapshot(self) -> Dict[str, Any]:
        active = [e for e in self.events.values() if e.status in ("COMPLETED", "SCHEDULED", "SCHEDULED_REDUCED")]
        cancelled = [e for e in self.events.values() if e.status == "CANCELLED"]
        total_spend = sum(self._event_total_cost(e, self.venues[e.venue_id]) for e in active if e.venue_id)
        assigned_vols = {vid for e in active for vid in e.volunteer_ids}
        unassigned_vols = sorted(set(self.volunteers.keys()) - assigned_vols)
        attendance_saved = sum(e.retained_attendance for e in active)
        events_saved_50pct = sum(1 for e in active if e.retained_attendance >= 0.5 * e.expected_attendance)
        skill_mismatches = sum(e.skill_mismatches for e in active)
        priority_sum = sum(e.priority * (e.retained_attendance / max(1, e.expected_attendance)) for e in active)
        cost_per_attendee = round(total_spend / max(1, attendance_saved), 2)
        value_per_1k = round((priority_sum * 1000.0) / max(1, total_spend), 4)

        vol_counts = {vid: 0 for vid in self.volunteers}
        for e in active:
            for vid in e.volunteer_ids:
                if vid in vol_counts:
                    vol_counts[vid] += 1
        n_vols = max(1, len(vol_counts))
        avg_shifts = round(sum(vol_counts.values()) / n_vols, 2)
        std_shifts = round((sum((c - avg_shifts) ** 2 for c in vol_counts.values()) / n_vols) ** 0.5, 2)

        util_ratios = [
            e.retained_attendance / max(1, self.venues[e.venue_id].capacity)
            for e in active if e.venue_id
        ]
        avg_venue_util_pct = round(100.0 * sum(util_ratios) / max(1, len(util_ratios)), 1)
        events_touched = len({c.event_id for c in self.change_log})
        invariants = self.verify_invariants()

        return {
            "festival_name": self.festival_name,
            "mode": self.mode,
            "step": self.step_count,
            "budget_total": self.budget_total,
            "total_spend": total_spend,
            "remaining_funds": self.budget_total - total_spend,
            "cost_per_retained_attendee": cost_per_attendee,
            "priority_value_per_1k_inr": value_per_1k,
            "active_events_count": len(active),
            "events_saved_50pct": events_saved_50pct,
            "events_touched": events_touched,
            "avg_shifts_per_volunteer": avg_shifts,
            "std_shifts_per_volunteer": std_shifts,
            "avg_venue_utilization_pct": avg_venue_util_pct,
            "completed_events_count": sum(1 for e in active if e.status == "COMPLETED"),
            "scheduled_events_count": sum(1 for e in active if e.status == "SCHEDULED"),
            "reduced_events_count": sum(1 for e in active if e.status == "SCHEDULED_REDUCED"),
            "cancelled_events_count": len(cancelled),
            "attendance_saved": attendance_saved,
            "skill_mismatches": skill_mismatches,
            "unassigned_volunteers_count": len(unassigned_vols),
            "unassigned_volunteers": unassigned_vols,
            "baseline": self.baseline,
            "invariants_ok": len(invariants) == 0,
            "invariant_errors": invariants,
            "venues": [asdict(v) for v in self.venues.values()],
            "schedule": [asdict(e) for e in sorted(self.events.values(), key=lambda x: (x.slot if x.slot is not None else 99, x.id))],
            "change_log": [asdict(c) for c in self.change_log],
        }
