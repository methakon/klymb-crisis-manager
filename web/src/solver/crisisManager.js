export const SLOTS = [
  "S1 (09:00-11:00)",
  "S2 (11:30-13:30)",
  "S3 (14:00-16:00)",
  "S4 (16:30-18:30)",
  "S5 (19:00-21:00)",
];

export const MIN_VIABLE_FRAC = 0.35;
export const TENT_CAP = 1200;
export const TENT_COST = 15000;

export function buildDefaultFestival(mode = "strict_capped") {
  const venues = [
    { id: "V01", name: "Main Auditorium", capacity: 1200, cost: 12000, open: true, is_overflow: false },
    { id: "V02", name: "Open Air Amphitheatre", capacity: 1000, cost: 10000, open: true, is_overflow: false },
    { id: "V03", name: "Innovation Hall", capacity: 450, cost: 6000, open: true, is_overflow: false },
    { id: "V04", name: "CS Seminar Complex", capacity: 300, cost: 4000, open: true, is_overflow: false },
    { id: "V05", name: "Robotics Arena", capacity: 350, cost: 5000, open: true, is_overflow: false },
    { id: "V06", name: "Fine Arts Pavilion", capacity: 250, cost: 3000, open: true, is_overflow: false },
    { id: "V07", name: "Sports Quad", capacity: 800, cost: 7000, open: true, is_overflow: false },
    { id: "V08", name: "Lecture Theatre A", capacity: 200, cost: 2000, open: true, is_overflow: false },
    { id: "V09", name: "Lecture Theatre B", capacity: 200, cost: 2000, open: true, is_overflow: false },
    { id: "V10", name: "Media & Gaming Lab", capacity: 180, cost: 2500, open: true, is_overflow: false },
  ];
  const skills = ["stage", "av", "tech", "crowd", "logistics"];
  const volunteers = [];
  for (let i = 1; i <= 50; i++) {
    const avail = i % 3 === 0 ? [0, 1, 2, 3] : i % 3 === 1 ? [1, 2, 3, 4] : [0, 1, 3, 4];
    volunteers.push({
      id: `VOL-${String(i).padStart(2, "0")}`,
      name: `Volunteer ${String(i).padStart(2, "0")}`,
      skill: skills[(i - 1) % skills.length],
      available_slots: avail,
    });
  }
  const rawEvents = [
    ["E01", "Opening Keynote & Lamp Lighting", 10, 950, 14000, 4, "stage", 0, "COMPLETED"],
    ["E02", "AI Hackathon Kickoff", 9, 400, 9000, 3, "tech", 0, "COMPLETED"],
    ["E03", "RoboWars Qualifiers", 8, 320, 11000, 3, "tech", 0, "COMPLETED"],
    ["E04", "Campus Treasure Hunt", 6, 600, 5000, 3, "crowd", 0, "COMPLETED"],
    ["E05", "Digital Art Exhibition", 5, 180, 4000, 2, "logistics", 0, "COMPLETED"],
    ["E06", "Competitive Coding Sprint", 8, 220, 6000, 2, "tech", 0, "COMPLETED"],
    ["E07", "LLM Systems Workshop", 9, 280, 8000, 2, "tech", 1, "UPCOMING"],
    ["E08", "Battle of Bands Prelims", 9, 850, 14000, 4, "av", 1, "UPCOMING"],
    ["E09", "Startup Pitch Finale", 10, 420, 11000, 3, "stage", 1, "UPCOMING"],
    ["E10", "Drone Racing Heats", 8, 700, 10000, 3, "crowd", 1, "UPCOMING"],
    ["E11", "Cybersecurity CTF", 8, 170, 6000, 2, "tech", 1, "UPCOMING"],
    ["E12", "Street Theatre Showcase", 7, 230, 4500, 2, "stage", 1, "UPCOMING"],
    ["E13", "Industry CTO Fireside", 10, 900, 13000, 3, "av", 2, "UPCOMING"],
    ["E14", "Autonomous Rover Finals", 9, 340, 11000, 3, "tech", 2, "UPCOMING"],
    ["E15", "Designathon Critique", 7, 260, 6000, 2, "logistics", 2, "UPCOMING"],
    ["E16", "Esports Valorant Semis", 8, 175, 7000, 2, "av", 2, "UPCOMING"],
    ["E17", "Parliamentary Debate", 6, 180, 3500, 2, "stage", 2, "UPCOMING"],
    ["E18", "3x3 Basketball Cup", 7, 650, 6500, 3, "crowd", 2, "UPCOMING"],
    ["E19", "Product Case Finals", 8, 380, 8500, 2, "logistics", 3, "UPCOMING"],
    ["E20", "Dance Crew Championship", 9, 950, 15000, 4, "stage", 3, "UPCOMING"],
    ["E21", "Quantum Computing Talk", 7, 190, 5000, 2, "av", 3, "UPCOMING"],
    ["E22", "FinTech Quant Challenge", 8, 240, 6500, 2, "tech", 3, "UPCOMING"],
    ["E23", "Photography Walk & Jury", 5, 160, 3000, 2, "logistics", 3, "UPCOMING"],
    ["E24", "Acoustic Unplugged Jam", 6, 400, 5500, 2, "av", 3, "UPCOMING"],
    ["E25", "Pro-Nite Headliner Concert", 10, 1150, 24000, 5, "crowd", 4, "UPCOMING"],
    ["E26", "Hackathon Grand Demo Day", 10, 430, 10000, 3, "tech", 4, "UPCOMING"],
    ["E27", "Fashion & Cosplay Gala", 8, 820, 13000, 4, "stage", 4, "UPCOMING"],
    ["E28", "Stand-Up Comedy Night", 9, 750, 12000, 3, "av", 4, "UPCOMING"],
    ["E29", "Closing Awards Ceremony", 9, 320, 7000, 2, "stage", 4, "UPCOMING"],
    ["E30", "Midnight Stargazing & Lo-Fi", 5, 170, 3500, 2, "logistics", 4, "UPCOMING"],
  ].map((r) => ({
    id: r[0],
    title: r[1],
    priority: r[2],
    expected_attendance: r[3],
    cost: r[4],
    required_volunteers: r[5],
    required_skill: r[6],
    preferred_slot: r[7],
    status: r[8],
    slot: null,
    venue_id: null,
    volunteer_ids: [],
    retained_attendance: 0,
    skill_mismatches: 0,
  }));

  return {
    budget_total: 500000,
    mode,
    venues,
    volunteers,
    events: rawEvents,
    step: 0,
    change_log: [],
    disruption_history: [],
    baseline: null,
  };
}

function clone(x) {
  return JSON.parse(JSON.stringify(x));
}

function findVolunteers(st, slot, count, skill, busyMap, volLoad, strictSkill) {
  if (!busyMap[slot]) busyMap[slot] = new Set();
  const busy = busyMap[slot];
  const candidates = st.volunteers
    .filter((v) => v.available_slots.includes(slot) && !busy.has(v.id) && (!strictSkill || v.skill === skill))
    .sort(
      (a, b) =>
        (a.skill === skill ? 0 : 1) - (b.skill === skill ? 0 : 1) ||
        (volLoad[a.id] || 0) - (volLoad[b.id] || 0) ||
        a.id.localeCompare(b.id)
    );
  if (candidates.length < count) return null;
  const chosen = candidates.slice(0, count);
  return { ids: chosen.map((v) => v.id), mm: chosen.filter((v) => v.skill !== skill).length };
}

export function ensureTent(st) {
  const tent = st.venues.find((v) => v.id === "V11");
  if (st.mode === "recovery_tent") {
    if (!tent) {
      st.venues.push({ id: "V11", name: "Emergency Overflow Marquee", capacity: TENT_CAP, cost: TENT_COST, open: true, is_overflow: true });
    } else {
      tent.open = true;
      tent.capacity = TENT_CAP;
      tent.cost = TENT_COST;
    }
  } else if (tent) {
    tent.open = false;
  }
}

export function reoptimize(st, label, cancelledSet, reserveInr = 0) {
  if (st.mode !== "recovery_tent") {
    reoptimizeOnce(st, label, cancelledSet, 0, reserveInr);
    return;
  }
  const snap0 = { venues: clone(st.venues), volunteers: clone(st.volunteers), events: clone(st.events), change_log: clone(st.change_log) };
  let bestScore = null;
  let bestSnap = null;
  for (const capSlots of [5, 4, 3, 2, 1, 0]) {
    st.venues = clone(snap0.venues);
    st.volunteers = clone(snap0.volunteers);
    st.events = clone(snap0.events);
    st.change_log = clone(snap0.change_log);
    reoptimizeOnce(st, label, cancelledSet, capSlots, reserveInr);
    const act = st.events.filter((e) => ["COMPLETED", "SCHEDULED", "SCHEDULED_REDUCED"].includes(e.status));
    const sc = [act.length, act.reduce((s, e) => s + e.retained_attendance, 0)];
    if (!bestScore || sc[0] > bestScore[0] || (sc[0] === bestScore[0] && sc[1] > bestScore[1])) {
      bestScore = sc;
      bestSnap = { venues: clone(st.venues), volunteers: clone(st.volunteers), events: clone(st.events), change_log: clone(st.change_log) };
    }
  }
  st.venues = bestSnap.venues;
  st.volunteers = bestSnap.volunteers;
  st.events = bestSnap.events;
  st.change_log = bestSnap.change_log;
}

function reoptimizeOnce(st, label, cancelledSet, maxTentSlots = 5, reserveInr = 0) {
  ensureTent(st);
  if (st.mode === "recovery_tent" && maxTentSlots === 0) {
    const t = st.venues.find((v) => v.id === "V11");
    if (t) t.open = false;
  }
  const prev = {};
  st.events.forEach((e) => {
    prev[e.id] = { status: e.status, slot: e.slot, venue_id: e.venue_id, ret: e.retained_attendance };
  });

  const usedSlots = {};
  const busyVols = {};
  const volLoad = {};
  st.volunteers.forEach((v) => { volLoad[v.id] = 0; });
  const volById = Object.fromEntries(st.volunteers.map((v) => [v.id, v]));
  const venueById = Object.fromEntries(st.venues.map((v) => [v.id, v]));
  const eventById = Object.fromEntries(st.events.map((e) => [e.id, e]));
  let spend = 0;

  st.events
    .filter((e) => e.status === "COMPLETED")
    .sort((a, b) => a.id.localeCompare(b.id))
    .forEach((ev) => {
      if (ev.slot === null) ev.slot = ev.preferred_slot;
      if (!ev.venue_id) {
        const fit = st.venues
          .filter((v) => !v.is_overflow && v.capacity >= ev.expected_attendance && !usedSlots[`${ev.slot}|${v.id}`])
          .sort((a, b) => a.capacity - b.capacity || a.cost - b.cost);
        ev.venue_id = fit[0].id;
      }
      ev.retained_attendance = Math.min(ev.expected_attendance, venueById[ev.venue_id].capacity);
      usedSlots[`${ev.slot}|${ev.venue_id}`] = ev.id;
      if (!ev.volunteer_ids.length) {
        const f = findVolunteers(st, ev.slot, ev.required_volunteers, ev.required_skill, busyVols, volLoad, false);
        if (f) {
          ev.volunteer_ids = f.ids;
          ev.skill_mismatches = f.mm;
        }
      } else {
        ev.skill_mismatches = ev.volunteer_ids.filter((id) => volById[id]?.skill !== ev.required_skill).length;
      }
      if (!busyVols[ev.slot]) busyVols[ev.slot] = new Set();
      ev.volunteer_ids.forEach((vid) => {
        busyVols[ev.slot].add(vid);
        volLoad[vid] = (volLoad[vid] || 0) + 1;
      });
      spend += ev.cost + venueById[ev.venue_id].cost;
    });

  const upcoming = [];
  st.events.forEach((ev) => {
    if (ev.status === "COMPLETED") return;
    if (cancelledSet.has(ev.id) || ev.status === "CANCELLED") {
      ev.status = "CANCELLED";
      ev.slot = null;
      ev.venue_id = null;
      ev.volunteer_ids = [];
      ev.retained_attendance = 0;
      ev.skill_mismatches = 0;
      return;
    }
    ev.status = "UPCOMING";
    ev.slot = null;
    ev.venue_id = null;
    ev.volunteer_ids = [];
    ev.retained_attendance = 0;
    ev.skill_mismatches = 0;
    upcoming.push(ev);
  });

  upcoming.sort(
    (a, b) =>
      b.priority - a.priority ||
      b.expected_attendance - a.expected_attendance ||
      b.expected_attendance / Math.max(1, b.cost) - a.expected_attendance / Math.max(1, a.cost) ||
      a.id.localeCompare(b.id)
  );
  const openVenues = st.venues.filter((v) => v.open);
  const allowCapped = st.mode === "strict_capped" || st.mode === "recovery_tent";
  const spendCap = Math.max(0, st.budget_total - (st.step > 0 ? reserveInr : 0));
  const tentUsed = () => Object.keys(usedSlots).filter((k) => k.endsWith("|V11")).length;
  const venueAllowed = (v) => !v.is_overflow || tentUsed() < maxTentSlots;

  function assignEv(ev, s, v, vols, mm) {
    const ret = Math.min(ev.expected_attendance, v.capacity);
    ev.status = ret === ev.expected_attendance ? "SCHEDULED" : "SCHEDULED_REDUCED";
    ev.slot = s;
    ev.venue_id = v.id;
    ev.volunteer_ids = vols;
    ev.retained_attendance = ret;
    ev.skill_mismatches = mm;
    usedSlots[`${s}|${v.id}`] = ev.id;
    vols.forEach((vid) => {
      busyVols[s].add(vid);
      volLoad[vid] = (volLoad[vid] || 0) + 1;
    });
    spend += ev.cost + v.cost;
  }

  function unassignEv(ev) {
    const s = ev.slot;
    const vid = ev.venue_id;
    const vols = [...ev.volunteer_ids];
    const mm = ev.skill_mismatches;
    const v = venueById[vid];
    delete usedSlots[`${s}|${vid}`];
    vols.forEach((id) => {
      busyVols[s].delete(id);
      volLoad[id] -= 1;
    });
    spend -= ev.cost + v.cost;
    ev.status = "UPCOMING";
    ev.slot = null;
    ev.venue_id = null;
    ev.volunteer_ids = [];
    ev.retained_attendance = 0;
    ev.skill_mismatches = 0;
    return { s, v, vols, mm };
  }

  function tryPlaceFull(ev, strictSkill, forbidden = null) {
    const slotOrder = [0, 1, 2, 3, 4].sort((a, b) => Math.abs(a - ev.preferred_slot) - Math.abs(b - ev.preferred_slot) || a - b);
    for (const s of slotOrder) {
      const f = findVolunteers(st, s, ev.required_volunteers, ev.required_skill, busyVols, volLoad, strictSkill);
      if (!f) continue;
      const cands = openVenues
        .filter(
          (v) =>
            venueAllowed(v) &&
            v.capacity >= ev.expected_attendance &&
            !usedSlots[`${s}|${v.id}`] &&
            (!forbidden || forbidden !== `${s}|${v.id}`) &&
            spend + ev.cost + v.cost <= spendCap
        )
        .sort(
          (a, b) =>
            (a.is_overflow ? 1 : 0) - (b.is_overflow ? 1 : 0) ||
            a.capacity - ev.expected_attendance - (b.capacity - ev.expected_attendance) ||
            a.cost - b.cost
        );
      if (cands.length) {
        assignEv(ev, s, cands[0], f.ids, f.mm);
        return true;
      }
    }
    return false;
  }

  let unplaced = [];
  for (const ev of upcoming) {
    if (!tryPlaceFull(ev, true) && !tryPlaceFull(ev, false)) unplaced.push(ev);
  }

  if (allowCapped && unplaced.length) {
    const still = [];
    for (const ev of unplaced) {
      let best = null;
      const better = (a, b) => {
        if (!b) return true;
        for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] > b[i];
        return false;
      };
      for (let s = 0; s < 5; s++) {
        const f =
          findVolunteers(st, s, ev.required_volunteers, ev.required_skill, busyVols, volLoad, true) ||
          findVolunteers(st, s, ev.required_volunteers, ev.required_skill, busyVols, volLoad, false);
        if (!f) continue;
        for (const v of openVenues) {
          const ret = Math.min(ev.expected_attendance, v.capacity);
          if (ret < MIN_VIABLE_FRAC * ev.expected_attendance) continue;
          if (!usedSlots[`${s}|${v.id}`]) {
            if (venueAllowed(v) && spend + ev.cost + v.cost <= spendCap) {
              const sc = [ret, -f.mm, -Math.abs(s - ev.preferred_slot), -v.cost];
              if (better(sc, best?.sc)) best = { sc, s, v, vols: f.ids, mm: f.mm, reloc: null };
            }
          } else {
            const occ = eventById[usedSlots[`${s}|${v.id}`]];
            if (!occ || occ.status === "COMPLETED" || occ.priority >= ev.priority) continue;
            const old = unassignEv(occ);
            if (tryPlaceFull(occ, true, `${s}|${v.id}`)) {
              const f2 =
                findVolunteers(st, s, ev.required_volunteers, ev.required_skill, busyVols, volLoad, true) ||
                findVolunteers(st, s, ev.required_volunteers, ev.required_skill, busyVols, volLoad, false);
              if (f2 && spend + ev.cost + v.cost <= spendCap) {
                const sc = [ret, -f2.mm, -Math.abs(s - ev.preferred_slot), -v.cost];
                if (better(sc, best?.sc)) best = { sc, s, v, vols: f2.ids, mm: f2.mm, reloc: occ.id };
              }
              unassignEv(occ);
            }
            assignEv(occ, old.s, old.v, old.vols, old.mm);
          }
        }
      }
      if (best) {
        if (best.reloc) {
          const occ = eventById[best.reloc];
          unassignEv(occ);
          tryPlaceFull(occ, true, `${best.s}|${best.v.id}`);
          const f2 =
            findVolunteers(st, best.s, ev.required_volunteers, ev.required_skill, busyVols, volLoad, true) ||
            findVolunteers(st, best.s, ev.required_volunteers, ev.required_skill, busyVols, volLoad, false);
          assignEv(ev, best.s, best.v, f2.ids, f2.mm);
        } else {
          assignEv(ev, best.s, best.v, best.vols, best.mm);
        }
      } else {
        still.push(ev);
      }
    }
    unplaced = still;
  }

  unplaced.forEach((ev) => {
    ev.status = "CANCELLED";
    ev.slot = null;
    ev.venue_id = null;
    ev.volunteer_ids = [];
    ev.retained_attendance = 0;
    ev.skill_mismatches = 0;
  });

  if (st.step > 0) {
    st.events
      .slice()
      .sort((a, b) => a.id.localeCompare(b.id))
      .forEach((ev) => {
        const old = prev[ev.id];
        if (old.status === "COMPLETED") return;
        if (old.status !== ev.status || old.slot !== ev.slot || old.venue_id !== ev.venue_id) {
          const oldCost = old.venue_id ? ev.cost + venueById[old.venue_id].cost : 0;
          const newCost = ev.venue_id ? ev.cost + venueById[ev.venue_id].cost : 0;
          let action = ev.status;
          let detail = `Placed in ${SLOTS[ev.slot]} (${ev.venue_id})`;
          if (ev.status === "CANCELLED" && old.status !== "CANCELLED") {
            action = "CANCELLED";
            detail = `Removed from ${old.slot !== null ? SLOTS[old.slot] : "unassigned"} / ${old.venue_id || "-"} (${label})`;
          } else if (ev.status === "SCHEDULED_REDUCED") {
            action = "REDUCED";
            detail = `Capped at ${ev.retained_attendance}/${ev.expected_attendance} in ${SLOTS[ev.slot]} (${ev.venue_id})`;
          } else if (ev.status === "SCHEDULED" && (old.status === "SCHEDULED" || old.status === "SCHEDULED_REDUCED")) {
            action = "MOVED";
            detail = `${SLOTS[old.slot]} (${old.venue_id}) → ${SLOTS[ev.slot]} (${ev.venue_id})`;
          }
          st.change_log.unshift({
            step: st.step,
            disruption: label,
            event_id: ev.id,
            event_title: ev.title,
            action,
            detail,
            budget_delta: newCost - oldCost,
            attendance_impact: ev.retained_attendance - old.ret,
          });
        }
      });
  }
}

export function applyOpOnState(st, kind, target, amount, reserveInr = 0) {
  st.step += 1;
  const cancelled = new Set();
  if (kind === "VENUE_CLOSE") {
    const v = st.venues.find((x) => x.id === target);
    if (v) v.open = false;
  } else if (kind === "SPEAKER_CANCEL") {
    cancelled.add(target);
  } else if (kind === "SPONSOR_WITHDRAW") {
    st.budget_total = Math.max(0, st.budget_total - amount);
  } else if (kind === "VOLUNTEER_DROP") {
    const compVols = new Set(st.events.filter((e) => e.status === "COMPLETED").flatMap((e) => e.volunteer_ids));
    const dropSet = new Set(st.volunteers.map((v) => v.id).filter((id) => !compVols.has(id)).sort().reverse().slice(0, amount));
    st.volunteers = st.volunteers.filter((v) => !dropSet.has(v.id));
  }
  st.disruption_history.push([kind, target, amount]);
  reoptimize(st, `${kind}:${target || amount}`, cancelled, reserveInr);
}

export function verifyInvariants(st) {
  const errs = [];
  const roomSlots = new Set();
  const volSlots = new Set();
  const venueById = Object.fromEntries(st.venues.map((v) => [v.id, v]));
  const volById = Object.fromEntries(st.volunteers.map((v) => [v.id, v]));
  let spend = 0;
  for (const ev of st.events) {
    if (["COMPLETED", "SCHEDULED", "SCHEDULED_REDUCED"].includes(ev.status)) {
      const v = venueById[ev.venue_id];
      if (!v || (ev.status !== "COMPLETED" && !v.open)) errs.push(`${ev.id} in closed venue`);
      if (v && ev.retained_attendance > v.capacity) errs.push(`${ev.id} retained > capacity`);
      if (roomSlots.has(`${ev.slot}|${ev.venue_id}`)) errs.push(`Double-booked ${ev.venue_id}`);
      roomSlots.add(`${ev.slot}|${ev.venue_id}`);
      if (ev.volunteer_ids.length < ev.required_volunteers) errs.push(`${ev.id} understaffed`);
      for (const vid of ev.volunteer_ids) {
        if (!volById[vid] || !volById[vid].available_slots.includes(ev.slot)) errs.push(`${ev.id} invalid volunteer ${vid}`);
        if (volSlots.has(`${ev.slot}|${vid}`)) errs.push(`Double-booked volunteer ${vid}`);
        volSlots.add(`${ev.slot}|${vid}`);
      }
      spend += ev.cost + v.cost;
    }
  }
  if (spend > st.budget_total) errs.push(`Budget exceeded: ${spend} > ${st.budget_total}`);
  return errs;
}

export function computeBenchmark(disruptionHistory) {
  const tiers = [
    ["hard_cap", "Tier 0: Cancel-Only (Hard Cap)"],
    ["strict_capped", "Tier 1: Strict Capped-Entry (Default)"],
    ["recovery_tent", "Tier 2: Recovery Overflow Tent (V11)"],
  ];
  return tiers.map(([mode, label]) => {
    const sim = buildDefaultFestival(mode);
    reoptimize(sim, "INITIAL_PLAN", new Set());
    disruptionHistory.forEach(([k, t, a]) => applyOpOnState(sim, k, t, a));
    const vById = Object.fromEntries(sim.venues.map((v) => [v.id, v]));
    const act = sim.events.filter((e) => ["COMPLETED", "SCHEDULED", "SCHEDULED_REDUCED"].includes(e.status));
    const saved50 = act.filter((e) => e.retained_attendance >= 0.5 * e.expected_attendance).length;
    const spend = act.reduce((s, e) => s + e.cost + vById[e.venue_id].cost, 0);
    const ret = act.reduce((s, e) => s + e.retained_attendance, 0);
    const mm = act.reduce((s, e) => s + e.skill_mismatches, 0);
    const assg = new Set(act.flatMap((e) => e.volunteer_ids));
    return { mode, label, saved: act.length, saved50, total: sim.events.length, ret, spend, rem: sim.budget_total - spend, mm, unassg: sim.volunteers.length - assg.size };
  });
}

export function computeTentCurve(disruptionHistory) {
  const rents = [5000, 10000, 15000, 19000, 20000, 25000];
  const reserve = 25000;
  return rents.map((rent) => {
    const sim = buildDefaultFestival("recovery_tent");
    ensureTent(sim);
    const tent = sim.venues.find((v) => v.id === "V11");
    if (tent) tent.cost = rent;
    reoptimize(sim, "INITIAL_PLAN", new Set());
    disruptionHistory.forEach(([k, t, a]) => applyOpOnState(sim, k, t, a, reserve));
    const vById = Object.fromEntries(sim.venues.map((v) => [v.id, v]));
    const act = sim.events.filter((e) => ["COMPLETED", "SCHEDULED", "SCHEDULED_REDUCED"].includes(e.status));
    const spend = act.reduce((s, e) => s + e.cost + vById[e.venue_id].cost, 0);
    const rem = sim.budget_total - spend;
    const ret = act.reduce((s, e) => s + e.retained_attendance, 0);
    return { rent, saved: act.length, total: sim.events.length, ret, spend, rem, fits: act.length === sim.events.length && rem >= reserve };
  });
}

export function parseNaturalDisruptions(st, text) {
  const ops = [];
  const lower = text.toLowerCase();
  if (/close|closed|flood|shut|unavailable|down/.test(lower)) {
    st.venues.forEach((v) => {
      if (!v.is_overflow && (new RegExp(`\\b${v.id.toLowerCase()}\\b`).test(lower) || lower.includes(v.name.toLowerCase()))) {
        ops.push(["VENUE_CLOSE", v.id, 0]);
      }
    });
  }
  if (/cancel|drop|sick|unavailable|pull/.test(lower)) {
    st.events.forEach((e) => {
      if (new RegExp(`\\b${e.id.toLowerCase()}\\b`).test(lower) || lower.includes(e.title.toLowerCase())) {
        ops.push(["SPEAKER_CANCEL", e.id, 0]);
      }
    });
  }
  const sponsorRe = /(?:sponsor|withdraw|cut|budget|pull\w*)\D{0,20}(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(lakh|lac|l|k)?/g;
  let m;
  while ((m = sponsorRe.exec(lower)) !== null) {
    const raw = parseFloat(m[1].replace(/,/g, ""));
    const unit = m[2] || "";
    const amt = unit === "k" ? Math.round(raw * 1000) : /l/.test(unit) ? Math.round(raw * 100000) : Math.round(raw);
    if (amt > 0) ops.push(["SPONSOR_WITHDRAW", "", amt]);
  }
  const vm = lower.match(/(\d+)\s+volunteer/);
  if (vm && /drop|lost|leave|absent|sick|unavailable/.test(lower)) {
    ops.push(["VOLUNTEER_DROP", "", parseInt(vm[1], 10)]);
  }
  return ops;
}
