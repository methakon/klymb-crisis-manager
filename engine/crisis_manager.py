"""The Crisis Manager — Dynamic College Festival Scheduler & Disruption Repair Engine.

Models a 5,000-attendee college festival across 10 venues, 30 events, 50 volunteers,
and a ₹5,00,000 INR budget. Handles live disruptions (venue closures, speaker
cancellations, sponsor withdrawals, volunteer drops, or natural-language crisis
descriptions) while keeping COMPLETED events immutable and enforcing hard capacity,
staffing, conflict, and budget invariants.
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


@dataclass
class Venue:
    id: str
    name: str
    capacity: int
    cost: int
    open: bool = True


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
    status: str = "UPCOMING"  # COMPLETED | SCHEDULED | UPCOMING | CANCELLED
    slot: Optional[int] = None
    venue_id: Optional[str] = None
    volunteer_ids: List[str] = field(default_factory=list)


@dataclass
class ChangeLogEntry:
    step: int
    disruption: str
    event_id: str
    event_title: str
    action: str  # KEPT_FIXED | SCHEDULED | MOVED | CANCELLED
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

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        cfg = deepcopy(config) if config else build_default_festival()
        self.festival_name: str = cfg["festival_name"]
        self.target_attendees: int = cfg["target_attendees"]
        self.budget_total: int = cfg["budget_total"]
        self.venues: Dict[str, Venue] = {v.id: v for v in cfg["venues"]}
        self.volunteers: Dict[str, Volunteer] = {v.id: v for v in cfg["volunteers"]}
        self.events: Dict[str, Event] = {e.id: e for e in cfg["events"]}
        self.step_count: int = 0
        self.change_log: List[ChangeLogEntry] = []
        self._build_initial_plan()
        self.baseline = self._summary_metrics()

    def _summary_metrics(self) -> Dict[str, int]:
        active = [e for e in self.events.values() if e.status in ("COMPLETED", "SCHEDULED")]
        spend = sum(self._event_total_cost(e, self.venues[e.venue_id]) for e in active if e.venue_id)
        assigned = {vid for e in active for vid in e.volunteer_ids}
        return {
            "active_events": len(active),
            "attendance": sum(e.expected_attendance for e in active),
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
    ) -> Optional[List[str]]:
        busy = busy_volunteers.setdefault(slot, set())
        candidates = [
            v for v in self.volunteers.values()
            if slot in v.available_slots and v.id not in busy
        ]
        # Skill match first, then fewest total shifts assigned so workload balances across all 50 volunteers
        candidates.sort(key=lambda v: (0 if v.skill == preferred_skill else 1, volunteer_load.get(v.id, 0), v.id))
        if len(candidates) < count:
            return None
        return [v.id for v in candidates[:count]]

    def _build_initial_plan(self) -> None:
        self._reoptimize(disruption_label="INITIAL_PLAN", cancelled_ids=set())

    def _reoptimize(self, disruption_label: str, cancelled_ids: Set[str]) -> None:
        """Preserve COMPLETED events; re-allocate upcoming events with swap rescue."""
        previous_state = {
            eid: (e.status, e.slot, e.venue_id, list(e.volunteer_ids))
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
                        [v for v in self.venues.values() if v.capacity >= ev.expected_attendance and (ev.slot, v.id) not in used_slots],
                        key=lambda v: (v.capacity, v.cost),
                    )
                    ev.venue_id = fit[0].id
                used_slots[(ev.slot, ev.venue_id)] = ev.id
                if not ev.volunteer_ids:
                    vols = self._find_volunteers(ev.slot, ev.required_volunteers, ev.required_skill, busy_volunteers, volunteer_load)
                    ev.volunteer_ids = vols or []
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
                continue
            ev.status = "UPCOMING"
            ev.slot = None
            ev.venue_id = None
            ev.volunteer_ids = []
            upcoming.append(ev)

        upcoming.sort(
            key=lambda e: (-e.priority, -(e.expected_attendance / max(1, e.cost)), e.id)
        )

        spend = fixed_spend
        open_venues = [v for v in self.venues.values() if v.open]
        unplaced: List[Event] = []

        def try_place(ev: Event) -> bool:
            nonlocal spend
            slot_order = sorted(range(len(SLOTS)), key=lambda s: (abs(s - ev.preferred_slot), s))
            for s in slot_order:
                vols = self._find_volunteers(s, ev.required_volunteers, ev.required_skill, busy_volunteers, volunteer_load)
                if vols is None:
                    continue
                candidate_venues = sorted(
                    [
                        v for v in open_venues
                        if v.capacity >= ev.expected_attendance
                        and (s, v.id) not in used_slots
                        and spend + self._event_total_cost(ev, v) <= self.budget_total
                    ],
                    key=lambda v: (v.capacity - ev.expected_attendance, v.cost),
                )
                if not candidate_venues:
                    continue
                chosen_venue = candidate_venues[0]
                ev.status = "SCHEDULED"
                ev.slot = s
                ev.venue_id = chosen_venue.id
                ev.volunteer_ids = vols
                used_slots[(s, chosen_venue.id)] = ev.id
                busy_volunteers[s].update(vols)
                for vid in vols:
                    volunteer_load[vid] = volunteer_load.get(vid, 0) + 1
                spend += self._event_total_cost(ev, chosen_venue)
                return True
            return False

        for ev in upcoming:
            if not try_place(ev):
                unplaced.append(ev)

        # 3. Swap/Displacement rescue pass: relocate a scheduled occupant to a smaller free venue
        # if doing so frees a large venue for an unplaced higher-attendance event
        for ev in unplaced:
            rescued = False
            for s in sorted(range(len(SLOTS)), key=lambda x: (abs(x - ev.preferred_slot), x)):
                big_venues = [
                    v for v in open_venues
                    if v.capacity >= ev.expected_attendance and (s, v.id) in used_slots
                ]
                for bv in sorted(big_venues, key=lambda v: (v.capacity, v.cost)):
                    occ_id = used_slots[(s, bv.id)]
                    occ = self.events[occ_id]
                    if occ.status == "COMPLETED":
                        continue
                    # Temporarily vacate occ and see if BOTH ev (in bv) and occ (elsewhere) fit
                    old_s, old_v, old_vols = occ.slot, occ.venue_id, list(occ.volunteer_ids)
                    del used_slots[(old_s, old_v)]
                    busy_volunteers[old_s].difference_update(old_vols)
                    for vid in old_vols:
                        volunteer_load[vid] -= 1
                    spend -= self._event_total_cost(occ, bv)

                    vols_ev = self._find_volunteers(s, ev.required_volunteers, ev.required_skill, busy_volunteers, volunteer_load)
                    if vols_ev is not None and spend + self._event_total_cost(ev, bv) <= self.budget_total:
                        ev.status = "SCHEDULED"
                        ev.slot = s
                        ev.venue_id = bv.id
                        ev.volunteer_ids = vols_ev
                        used_slots[(s, bv.id)] = ev.id
                        busy_volunteers[s].update(vols_ev)
                        for vid in vols_ev:
                            volunteer_load[vid] += 1
                        spend += self._event_total_cost(ev, bv)

                        if try_place(occ):
                            rescued = True
                            break
                        # Rollback ev if occ couldn't be relocated
                        del used_slots[(s, bv.id)]
                        busy_volunteers[s].difference_update(vols_ev)
                        for vid in vols_ev:
                            volunteer_load[vid] -= 1
                        spend -= self._event_total_cost(ev, bv)
                        ev.status = "UPCOMING"
                        ev.slot = None
                        ev.venue_id = None
                        ev.volunteer_ids = []

                    # Restore occ
                    occ.status = "SCHEDULED"
                    occ.slot = old_s
                    occ.venue_id = old_v
                    occ.volunteer_ids = old_vols
                    used_slots[(old_s, old_v)] = occ.id
                    busy_volunteers[old_s].update(old_vols)
                    for vid in old_vols:
                        volunteer_load[vid] += 1
                    spend += self._event_total_cost(occ, bv)
                if rescued:
                    break

            if not rescued:
                ev.status = "CANCELLED"
                ev.slot = None
                ev.venue_id = None
                ev.volunteer_ids = []

        if self.step_count > 0:
            for eid in sorted(self.events.keys()):
                ev = self.events[eid]
                old_status, old_slot, old_venue, _ = previous_state[eid]
                if old_status == "COMPLETED":
                    continue
                if old_status != ev.status or old_slot != ev.slot or old_venue != ev.venue_id:
                    old_cost = (ev.cost + self.venues[old_venue].cost) if old_venue else 0
                    new_cost = (ev.cost + self.venues[ev.venue_id].cost) if ev.venue_id else 0
                    if ev.status == "CANCELLED" and old_status != "CANCELLED":
                        action = "CANCELLED"
                        detail = f"Removed from {SLOTS[old_slot] if old_slot is not None else 'unassigned'} / {old_venue or '-'} due to {disruption_label}"
                        att_delta = -ev.expected_attendance
                    elif ev.status == "SCHEDULED" and old_status == "SCHEDULED":
                        action = "MOVED"
                        detail = f"{SLOTS[old_slot]} ({old_venue}) -> {SLOTS[ev.slot]} ({ev.venue_id})"
                        att_delta = 0
                    else:
                        action = ev.status
                        detail = f"Updated -> {SLOTS[ev.slot] if ev.slot is not None else '-'} ({ev.venue_id or '-'})"
                        att_delta = ev.expected_attendance if ev.status == "SCHEDULED" else 0
                    self.change_log.append(
                        ChangeLogEntry(
                            step=self.step_count,
                            disruption=disruption_label,
                            event_id=ev.id,
                            event_title=ev.title,
                            action=action,
                            detail=detail,
                            budget_delta=new_cost - old_cost,
                            attendance_impact=att_delta,
                        )
                    )

    def parse_natural_disruptions(self, text: str) -> List[Tuple[str, str, int]]:
        """Parse plain-English crisis commands into structured disruption tuples."""
        ops: List[Tuple[str, str, int]] = []
        lower = text.lower()

        # 1. Venue closures by ID or name
        for vid, v in self.venues.items():
            if re.search(rf"\b{re.escape(vid.lower())}\b", lower) or v.name.lower() in lower:
                if any(w in lower for w in ("close", "closed", "flood", "shut", "unavailable", "down")):
                    ops.append(("VENUE_CLOSE", vid, 0))

        # 2. Event/Speaker cancellations by ID or title
        for eid, e in self.events.items():
            if re.search(rf"\b{re.escape(eid.lower())}\b", lower) or e.title.lower() in lower:
                if any(w in lower for w in ("cancel", "drop", "sick", "unavailable", "pull")):
                    ops.append(("SPEAKER_CANCEL", eid, 0))

        # 3. Sponsor withdrawal amounts (e.g. 1.2L, 1,20,000, 100000, 50k)
        for m in re.finditer(r"(?:sponsor|withdraw|cut|budget|pull\w*)\D{0,20}(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(lakh|lac|l|k)?", lower):
            raw_num = float(m.group(1).replace(",", ""))
            unit = m.group(2) or ""
            if unit in ("lakh", "lac", "l"):
                amt = int(raw_num * 100000)
            elif unit == "k":
                amt = int(raw_num * 1000)
            else:
                amt = int(raw_num)
            if amt > 0:
                ops.append(("SPONSOR_WITHDRAW", "", amt))

        # 4. Volunteer drops (e.g. "drop 8 volunteers")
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
                vid
                for ev in self.events.values()
                if ev.status == "COMPLETED"
                for vid in ev.volunteer_ids
            }
            droppable = [vid for vid in sorted(self.volunteers.keys(), reverse=True) if vid not in completed_vols]
            for vid in droppable[:drop_n]:
                del self.volunteers[vid]
        else:
            raise ValueError(f"Unsupported disruption kind: {kind}")

        self._reoptimize(disruption_label=label, cancelled_ids=cancelled)
        return self.snapshot()

    def verify_invariants(self) -> List[str]:
        errors: List[str] = []
        seen_room_slots: Set[Tuple[int, str]] = set()
        seen_vol_slots: Set[Tuple[int, str]] = set()
        total_spend = 0

        for ev in self.events.values():
            if ev.status in ("COMPLETED", "SCHEDULED"):
                if ev.slot is None or ev.venue_id is None:
                    errors.append(f"{ev.id} missing slot or venue")
                    continue
                venue = self.venues[ev.venue_id]
                if ev.status == "SCHEDULED" and not venue.open:
                    errors.append(f"{ev.id} scheduled in closed venue {venue.id}")
                if venue.capacity < ev.expected_attendance:
                    errors.append(f"{ev.id} attendance {ev.expected_attendance} > {venue.id} capacity {venue.capacity}")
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
        active = [e for e in self.events.values() if e.status in ("COMPLETED", "SCHEDULED")]
        cancelled = [e for e in self.events.values() if e.status == "CANCELLED"]
        total_spend = sum(self._event_total_cost(e, self.venues[e.venue_id]) for e in active if e.venue_id)
        assigned_vols = {vid for e in active for vid in e.volunteer_ids}
        unassigned_vols = sorted(set(self.volunteers.keys()) - assigned_vols)
        attendance_saved = sum(e.expected_attendance for e in active)
        invariants = self.verify_invariants()

        return {
            "festival_name": self.festival_name,
            "step": self.step_count,
            "budget_total": self.budget_total,
            "total_spend": total_spend,
            "remaining_funds": self.budget_total - total_spend,
            "active_events_count": len(active),
            "completed_events_count": sum(1 for e in active if e.status == "COMPLETED"),
            "scheduled_events_count": sum(1 for e in active if e.status == "SCHEDULED"),
            "cancelled_events_count": len(cancelled),
            "attendance_saved": attendance_saved,
            "unassigned_volunteers_count": len(unassigned_vols),
            "unassigned_volunteers": unassigned_vols,
            "baseline": self.baseline,
            "invariants_ok": len(invariants) == 0,
            "invariant_errors": invariants,
            "venues": [asdict(v) for v in self.venues.values()],
            "schedule": [asdict(e) for e in sorted(self.events.values(), key=lambda x: (x.slot if x.slot is not None else 99, x.id))],
            "change_log": [asdict(c) for c in self.change_log],
        }
