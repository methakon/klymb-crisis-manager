import React, { useMemo, useState } from "react";
import {
  SLOTS,
  applyOpOnState,
  buildDefaultFestival,
  computeBenchmark,
  computeTentCurve,
  parseNaturalDisruptions,
  reoptimize,
  verifyInvariants,
} from "./solver/crisisManager";

function createInitialState(mode = "strict_capped") {
  const st = buildDefaultFestival(mode);
  reoptimize(st, "INITIAL_PLAN", new Set());
  const active = st.events.filter((e) => ["COMPLETED", "SCHEDULED", "SCHEDULED_REDUCED"].includes(e.status));
  st.baseline = {
    active: active.length,
    attendance: active.reduce((s, e) => s + e.retained_attendance, 0),
  };
  return st;
}

const MODE_LABELS = {
  hard_cap: "Tier 0 · Cancel-Only",
  strict_capped: "Tier 1 · Strict capped",
  recovery_tent: "Tier 2 · Overflow tent",
};

export default function App() {
  const [state, setState] = useState(() => createInitialState("strict_capped"));
  const [activeTab, setActiveTab] = useState("matrix");
  const [nlInput, setNlInput] = useState("");
  const [nlMsg, setNlMsg] = useState("");
  const [selectedVenue, setSelectedVenue] = useState("V01");
  const [selectedEvent, setSelectedEvent] = useState("E07");
  const [sponsorAmt, setSponsorAmt] = useState("100000");
  const [showJsonModal, setShowJsonModal] = useState(false);
  const [customJson, setCustomJson] = useState("");

  const venueById = useMemo(() => Object.fromEntries(state.venues.map((v) => [v.id, v])), [state.venues]);
  const activeEvents = useMemo(
    () => state.events.filter((e) => ["COMPLETED", "SCHEDULED", "SCHEDULED_REDUCED"].includes(e.status)),
    [state.events]
  );
  const completedCount = activeEvents.filter((e) => e.status === "COMPLETED").length;
  const fullCount = activeEvents.filter((e) => e.status === "SCHEDULED").length;
  const reducedCount = activeEvents.filter((e) => e.status === "SCHEDULED_REDUCED").length;
  const spend = activeEvents.reduce((s, e) => s + e.cost + venueById[e.venue_id].cost, 0);
  const attendance = activeEvents.reduce((s, e) => s + e.retained_attendance, 0);
  const mismatches = activeEvents.reduce((s, e) => s + e.skill_mismatches, 0);
  const assigned = new Set(activeEvents.flatMap((e) => e.volunteer_ids));
  const unassigned = state.volunteers.filter((v) => !assigned.has(v.id));
  const invariants = useMemo(() => verifyInvariants(state), [state]);

  const baseAtt = state.baseline ? state.baseline.attendance : attendance;
  const attPct = ((attendance / Math.max(1, baseAtt)) * 100).toFixed(1);
  const spendPct = Math.min(100, (spend / Math.max(1, state.budget_total)) * 100).toFixed(0);
  const eventsPct = Math.min(100, (activeEvents.length / Math.max(1, state.events.length)) * 100).toFixed(0);
  const volPct = Math.min(100, (assigned.size / Math.max(1, state.volunteers.length)) * 100).toFixed(0);

  const openVenuesSelect = state.venues.filter((v) => v.open && !v.is_overflow);
  const closedVenuesCount = state.venues.filter((v) => !v.open && !v.is_overflow).length;
  const scheduledSelect = state.events.filter((e) => ["SCHEDULED", "SCHEDULED_REDUCED"].includes(e.status));
  const movedSet = new Set(state.change_log.filter((c) => ["MOVED", "REDUCED"].includes(c.action)).map((c) => c.event_id));
  const visibleVenues = state.venues.filter((v) => !v.is_overflow || v.open);

  const benchmarkRows = useMemo(() => computeBenchmark(state.disruption_history), [state.disruption_history]);
  const tentCurveRows = useMemo(() => computeTentCurve(state.disruption_history), [state.disruption_history]);

  function mutate(fn) {
    setState((prev) => {
      const next = JSON.parse(JSON.stringify(prev));
      fn(next);
      return next;
    });
  }

  function handleMode(mode) {
    mutate((st) => {
      st.mode = mode;
      reoptimize(st, `MODE:${mode}`, new Set());
    });
  }

  function handleReset(keepMode = state.mode) {
    setState(createInitialState(keepMode));
    setNlMsg("");
  }

  function handleTwoVenues() {
    const fresh = createInitialState(state.mode);
    applyOpOnState(fresh, "VENUE_CLOSE", "V01", 0);
    applyOpOnState(fresh, "VENUE_CLOSE", "V02", 0);
    setState(fresh);
  }

  function handleFullCrisis() {
    const fresh = createInitialState(state.mode);
    applyOpOnState(fresh, "VENUE_CLOSE", "V01", 0);
    applyOpOnState(fresh, "VENUE_CLOSE", "V02", 0);
    applyOpOnState(fresh, "SPEAKER_CANCEL", "E13", 0);
    applyOpOnState(fresh, "SPONSOR_WITHDRAW", "", 120000);
    setState(fresh);
  }

  function handleNL() {
    const text = nlInput.trim();
    if (!text) return;
    const ops = parseNaturalDisruptions(state, text);
    if (!ops.length) {
      setNlMsg("No matching venue, event, sponsor amount, or volunteer drop detected.");
      return;
    }
    mutate((st) => {
      ops.forEach(([k, t, a]) => applyOpOnState(st, k, t, a));
    });
    setNlMsg(`Applied ${ops.length} disruption(s): ${ops.map(([k, t, a]) => `${k}:${t || a}`).join(" · ")}`);
  }

  function downloadJson() {
    const blob = new Blob([JSON.stringify(state, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `crisis-manager-${state.mode}-step-${state.step}.json`;
    a.click();
  }

  function applyCustomJson() {
    try {
      const data = JSON.parse(customJson);
      const st = {
        budget_total: data.budget_total || 500000,
        mode: data.mode || state.mode,
        venues: data.venues,
        volunteers: data.volunteers,
        events: data.events,
        step: 0,
        change_log: [],
        disruption_history: [],
        baseline: null,
      };
      reoptimize(st, "CUSTOM_LOAD", new Set());
      const act = st.events.filter((e) => ["COMPLETED", "SCHEDULED", "SCHEDULED_REDUCED"].includes(e.status));
      st.baseline = { active: act.length, attendance: act.reduce((s, e) => s + e.retained_attendance, 0) };
      setState(st);
      setShowJsonModal(false);
    } catch (err) {
      alert("Invalid JSON: " + err.message);
    }
  }

  return (
    <>
      <header className="topbar">
        <div className="brand-row">
          <div className="brand-icon">⚡</div>
          <div className="brand">
            <h1>
              The Crisis Manager <span className="pill version">v1.0.3 · React</span>
            </h1>
            <p>5,000 Attendees · 50 Volunteers · 10 Venues · 30 Events · ₹5,00,000 Budget</p>
          </div>
        </div>
        <div className="top-actions">
          <span className={`pill ${invariants.length ? "dark-bad" : "dark-ok"}`}>
            {invariants.length ? `✖ ${invariants.length} Violations` : "● 0 Invariant Violations"}
          </span>
          <button className="ghost" onClick={() => setShowJsonModal((v) => !v)}>Load JSON</button>
          <button className="ghost" onClick={downloadJson}>Export JSON</button>
          <button className="ghost" onClick={() => handleReset()}>Reset</button>
        </div>
      </header>

      <div className="console-wrap">
        <div className="console-head">
          <div>
            <div className="eyebrow">FESTIVAL OPS / RECOVERY CONTROL</div>
            <h2>Operations Command Console</h2>
            <p className="sub">Dynamic College Festival Rescheduler · Team <strong className="mono">S73KW6</strong></p>
          </div>
          <div className="snapshot-badge">
            <div className="snapshot-icon">∿</div>
            <div>
              <div className="mono" style={{ fontSize: "0.68rem", color: "var(--muted)" }}>RECOVERY SNAPSHOT</div>
              <div style={{ fontWeight: 700, fontSize: "0.86rem" }}>{MODE_LABELS[state.mode]}</div>
            </div>
          </div>
        </div>

        <div className="policy-bar">
          <div className="policy-label">Recovery Policy Tier</div>
          <div className="policy-tabs">
            {[
              ["hard_cap", "Tier 0: Cancel-Only"],
              ["strict_capped", "✓ Tier 1: Strict Capped (Default, 0.35)"],
              ["recovery_tent", "Tier 2: Overflow Tent V11 (1,200 @ ₹15k)"],
            ].map(([m, label]) => (
              <button key={m} className={`mode-btn ${state.mode === m ? "active" : ""}`} onClick={() => handleMode(m)}>
                {label}
              </button>
            ))}
          </div>
        </div>

        <div className="layout">
          <aside style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div className="card">
              <div className="card-head">
                <span>⚡ Natural-Language Crisis</span>
                <span className="mono" style={{ color: "var(--muted)" }}>01</span>
              </div>
              <div className="card-body">
                <div className="field">
                  <label>Describe the disruptions in your own words.</label>
                  <textarea
                    rows={2}
                    value={nlInput}
                    onChange={(e) => setNlInput(e.target.value)}
                    placeholder="Main Auditorium and V02 closed, E13 speaker cancelled, sponsor cut 1.2L"
                  />
                </div>
                <button style={{ width: "100%" }} onClick={handleNL}>Apply Crisis Prompt →</button>
                {nlMsg && <div className="nl-msg">{nlMsg}</div>}
                <div className="quick-pills">
                  <button className="quick-pill-btn blue" onClick={handleTwoVenues}>⚡ Demo: Close 2 Venues (V01 + V02)</button>
                  <button className="quick-pill-btn amber" onClick={handleFullCrisis}>🔥 Full Compound Crisis</button>
                  <button className="quick-pill-btn violet" onClick={() => mutate((st) => applyOpOnState(st, "VOLUNTEER_DROP", "", 8))}>
                    👥 Drop 8 Volunteers
                  </button>
                </div>
              </div>
            </div>

            <div className="card">
              <div className="card-head">
                <span>Structured Disruptions</span>
                <span className="mono" style={{ color: "var(--muted)" }}>02</span>
              </div>
              <div className="card-body">
                <div className="field">
                  <label>Close Venue</label>
                  <div style={{ display: "flex", gap: 6 }}>
                    <select value={openVenuesSelect.some((v) => v.id === selectedVenue) ? selectedVenue : openVenuesSelect[0]?.id || ""} onChange={(e) => setSelectedVenue(e.target.value)}>
                      {openVenuesSelect.map((v) => (
                        <option key={v.id} value={v.id}>{v.id} · {v.name} ({v.capacity})</option>
                      ))}
                    </select>
                    <button
                      className="danger"
                      onClick={() => {
                        const target = openVenuesSelect.some((v) => v.id === selectedVenue) ? selectedVenue : openVenuesSelect[0]?.id;
                        if (target) mutate((st) => applyOpOnState(st, "VENUE_CLOSE", target, 0));
                      }}
                    >
                      Close
                    </button>
                  </div>
                </div>

                <div className="field">
                  <label>Cancel Speaker / Event</label>
                  <div style={{ display: "flex", gap: 6 }}>
                    <select value={scheduledSelect.some((e) => e.id === selectedEvent) ? selectedEvent : scheduledSelect[0]?.id || ""} onChange={(e) => setSelectedEvent(e.target.value)}>
                      {scheduledSelect.map((e) => (
                        <option key={e.id} value={e.id}>{e.id} · {e.title}</option>
                      ))}
                    </select>
                    <button
                      className="danger"
                      onClick={() => {
                        const target = scheduledSelect.some((e) => e.id === selectedEvent) ? selectedEvent : scheduledSelect[0]?.id;
                        if (target) mutate((st) => applyOpOnState(st, "SPEAKER_CANCEL", target, 0));
                      }}
                    >
                      Cancel
                    </button>
                  </div>
                </div>

                <div className="field" style={{ marginBottom: 0 }}>
                  <label>Sponsor Withdrawal (INR)</label>
                  <div style={{ display: "flex", gap: 6 }}>
                    <input type="number" min={5000} step={5000} value={sponsorAmt} onChange={(e) => setSponsorAmt(e.target.value)} />
                    <button
                      className="danger"
                      onClick={() => {
                        const amt = parseInt(sponsorAmt || "0", 10);
                        if (amt > 0) mutate((st) => applyOpOnState(st, "SPONSOR_WITHDRAW", "", amt));
                      }}
                    >
                      Apply
                    </button>
                  </div>
                </div>
              </div>
            </div>

            <div className="card">
              <div className="card-head">
                <span>Before vs. After Impact</span>
                <span className="mono" style={{ color: "var(--muted)" }}>03</span>
              </div>
              <div className="card-body">
                <div className="impact-grid">
                  <div className="impact-tile green">
                    <div className="tlabel">Events Saved</div>
                    <div className="tval">{activeEvents.length}/{state.events.length} · {eventsPct}%</div>
                  </div>
                  <div className="impact-tile blue">
                    <div className="tlabel">Attendance Retained</div>
                    <div className="tval">{attendance.toLocaleString("en-IN")} · {attPct}%</div>
                  </div>
                  <div className="impact-tile amber">
                    <div className="tlabel">Capped-Entry</div>
                    <div className="tval">{reducedCount}</div>
                  </div>
                  <div className="impact-tile red">
                    <div className="tlabel">Cancelled</div>
                    <div className="tval">{state.events.length - activeEvents.length}</div>
                  </div>
                </div>
              </div>
            </div>

            {showJsonModal && (
              <div className="card">
                <div className="card-head"><span>Custom Dataset JSON</span></div>
                <div className="card-body">
                  <textarea rows={5} className="mono" value={customJson} onChange={(e) => setCustomJson(e.target.value)} placeholder='{"budget_total": 500000, ...}' />
                  <div style={{ display: "flex", gap: 6, marginTop: 8 }}>
                    <button onClick={applyCustomJson}>Apply</button>
                    <button className="secondary" onClick={() => setCustomJson(JSON.stringify(state, null, 2))}>Fill Current</button>
                    <button className="secondary" onClick={() => setShowJsonModal(false)}>Close</button>
                  </div>
                </div>
              </div>
            )}
          </aside>

          <section>
            <div className="kpis">
              <div className="kpi ok">
                <div className="label">✓ Events Saved</div>
                <div className="val">{activeEvents.length} / {state.events.length}</div>
                <div className="sub">{completedCount} FIXED · {fullCount} FULL · {reducedCount} CAPPED</div>
                <div className="progress-wrap"><div className="progress-bar" style={{ width: `${eventsPct}%`, background: "var(--ok)" }} /></div>
              </div>
              <div className="kpi">
                <div className="label">∿ Attendance Retained</div>
                <div className="val">{attendance.toLocaleString("en-IN")}</div>
                <div className="sub">{attPct}% of {baseAtt.toLocaleString("en-IN")} baseline</div>
                <div className="progress-wrap"><div className="progress-bar" style={{ width: `${Math.min(100, attPct)}%` }} /></div>
              </div>
              <div className="kpi fixed">
                <div className="label">₹ Total Spend / Budget</div>
                <div className="val">₹{spend.toLocaleString("en-IN")}</div>
                <div className="sub">₹{(state.budget_total - spend).toLocaleString("en-IN")} left of ₹{state.budget_total.toLocaleString("en-IN")}</div>
                <div className="progress-wrap"><div className="progress-bar" style={{ width: `${spendPct}%`, background: "var(--fixed)" }} /></div>
              </div>
              <div className="kpi">
                <div className="label">👥 Volunteers Assigned</div>
                <div className="val">{assigned.size} / {state.volunteers.length}</div>
                <div className="sub">{unassigned.length} idle · {mismatches} skill mismatch</div>
                <div className="progress-wrap"><div className="progress-bar" style={{ width: `${volPct}%` }} /></div>
              </div>
              <div className="kpi warn">
                <div className="label">📍 Venues Open</div>
                <div className="val">{openVenuesSelect.length} / 10</div>
                <div className="sub">{state.step} disruption{state.step === 1 ? "" : "s"}</div>
                <div className="progress-wrap"><div className="progress-bar" style={{ width: `${openVenuesSelect.length * 10}%`, background: "var(--warn)" }} /></div>
              </div>
            </div>

            <div className="tabs-shell">
              {[
                ["matrix", "Timetable Matrix (5×10)"],
                ["benchmark", "3-Tier Benchmark & Tent Curve"],
                ["schedule", "Event List (30)"],
                ["changelog", "Change Log"],
                ["resources", "Venues & Volunteers"],
              ].map(([id, label]) => (
                <button key={id} className={`tab ${activeTab === id ? "active" : ""}`} onClick={() => setActiveTab(id)}>
                  {label}
                </button>
              ))}
            </div>

            {activeTab === "matrix" && (
              <div className="card">
                <div className="card-head">
                  <div>
                    <div style={{ fontWeight: 700 }}>Timetable Matrix</div>
                    <div style={{ fontSize: "0.74rem", color: "var(--muted)", fontWeight: 400 }}>
                      5 slots · {visibleVenues.length} venues · {state.step ? "Post-disruption schedule" : "Initial feasible plan"}
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: 12, fontSize: "0.74rem", color: "var(--muted)" }}>
                    <span>● Scheduled</span>
                    <span style={{ color: "var(--fixed)" }}>● Completed</span>
                    <span style={{ color: "var(--warn)" }}>● Moved / capped</span>
                  </div>
                </div>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>SLOT</th>
                        {visibleVenues.map((v) => (
                          <th key={v.id} className={v.open ? "" : "closed-col"}>
                            {v.id}<br />{v.open ? v.name : "(CLOSED)"}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {SLOTS.map((sname, sIdx) => (
                        <tr key={sname}>
                          <td className="mono"><strong>{sname.split(" ")[0]}</strong><br /><span style={{ color: "var(--muted)", fontSize: "0.68rem" }}>{sname.slice(3)}</span></td>
                          {visibleVenues.map((v) => {
                            if (!v.open) return <td key={v.id} className="closed-col">×</td>;
                            const ev = activeEvents.find((e) => e.slot === sIdx && e.venue_id === v.id);
                            if (!ev) return <td key={v.id} style={{ color: "var(--muted)", textAlign: "center" }}>—</td>;
                            const cls = ev.status === "COMPLETED" ? "fixed" : movedSet.has(ev.id) ? "moved" : "";
                            return (
                              <td key={v.id}>
                                <div className={`cell-card ${cls}`}>
                                  <div className="mono" style={{ display: "flex", justifyContent: "space-between" }}>
                                    <strong>{ev.id}</strong>
                                    <span>P{ev.priority}</span>
                                  </div>
                                  <div style={{ fontWeight: 600, marginTop: 2 }}>{ev.title}</div>
                                  <div className="mono" style={{ color: "var(--muted)", marginTop: 3, fontSize: "0.68rem" }}>
                                    {ev.status === "SCHEDULED_REDUCED" ? `${ev.retained_attendance} CAP` : ev.retained_attendance} · {ev.volunteer_ids.length}v
                                  </div>
                                </div>
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="matrix-footer mono">
                  <span style={{ color: "var(--ok)", fontWeight: 600 }}>{activeEvents.length} EVENTS PLACED</span>
                  <span>{reducedCount} CAPPED / {closedVenuesCount} VENUES CLOSED</span>
                </div>
              </div>
            )}

            {activeTab === "benchmark" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                <div className="card">
                  <div className="card-head"><span>3-Tier Recovery Benchmark (Current Disruption Sequence)</span></div>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Recovery Tier</th><th>Saved</th><th>≥50% Retained</th><th>Attendance</th>
                          <th>Spend</th><th>Remaining</th><th>Skill MM</th><th>Idle Vols</th>
                        </tr>
                      </thead>
                      <tbody>
                        {benchmarkRows.map((r) => (
                          <tr key={r.mode}>
                            <td><strong>{r.label}</strong> {r.mode === state.mode && <span className="pill ok">ACTIVE</span>}</td>
                            <td>{r.saved}/{r.total}</td>
                            <td>{r.saved50}/{r.total}</td>
                            <td>{r.ret.toLocaleString("en-IN")} ({((r.ret / 13785) * 100).toFixed(1)}%)</td>
                            <td>₹{r.spend.toLocaleString("en-IN")}</td>
                            <td>₹{r.rem.toLocaleString("en-IN")}</td>
                            <td>{r.mm}</td>
                            <td>{r.unassg}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div className="card">
                  <div className="card-head"><span>Tier 2 Overflow Tent Rent Trade-Off (₹25,000 Safety Reserve)</span></div>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr><th>Rent / Slot</th><th>Saved</th><th>Attendance</th><th>Total Spend</th><th>Remaining</th><th>Reserve Status</th></tr>
                      </thead>
                      <tbody id="tent-curve-body">
                        {tentCurveRows.map((c) => (
                          <tr key={c.rent}>
                            <td className="mono">₹{c.rent.toLocaleString("en-IN")}</td>
                            <td>{c.saved}/{c.total}</td>
                            <td>{c.ret.toLocaleString("en-IN")}</td>
                            <td>₹{c.spend.toLocaleString("en-IN")}</td>
                            <td>₹{c.rem.toLocaleString("en-IN")}</td>
                            <td><span className={`pill ${c.fits ? "ok" : "bad"}`}>{c.fits ? "FITS (≥₹25k reserve)" : "OVER RESERVE"}</span></td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}

            {activeTab === "schedule" && (
              <div className="card">
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr><th>ID</th><th>Event</th><th>Slot</th><th>Venue</th><th>Status</th><th>Prio</th><th>Retained / Exp</th><th>Volunteers</th><th>Cost</th></tr>
                    </thead>
                    <tbody>
                      {state.events
                        .slice()
                        .sort((a, b) => (a.slot ?? 99) - (b.slot ?? 99) || a.id.localeCompare(b.id))
                        .map((e) => {
                          const cls = e.status === "COMPLETED" ? "fixed" : e.status === "SCHEDULED" ? "ok" : e.status === "SCHEDULED_REDUCED" ? "warn" : "bad";
                          const v = e.venue_id ? venueById[e.venue_id] : null;
                          return (
                            <tr key={e.id}>
                              <td className="mono">{e.id}</td>
                              <td>{e.title}</td>
                              <td>{e.slot !== null ? SLOTS[e.slot] : "—"}</td>
                              <td>{v ? `${v.id} (${v.name})` : "—"}</td>
                              <td><span className={`pill ${cls}`}>{e.status}</span></td>
                              <td>P{e.priority}</td>
                              <td>{e.retained_attendance} / {e.expected_attendance}</td>
                              <td className="mono">{e.volunteer_ids.length ? e.volunteer_ids.join(", ") : "—"}</td>
                              <td>{v ? `₹${(e.cost + v.cost).toLocaleString("en-IN")}` : "—"}</td>
                            </tr>
                          );
                        })}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {activeTab === "changelog" && (
              <div className="card">
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr><th>Step</th><th>Disruption</th><th>Event</th><th>Action</th><th>Explanation</th><th>Budget Δ</th><th>Attendance Δ</th></tr>
                    </thead>
                    <tbody>
                      {state.change_log.length ? (
                        state.change_log.map((c, idx) => (
                          <tr key={`${c.step}-${c.event_id}-${idx}`}>
                            <td>#{c.step}</td>
                            <td className="mono">{c.disruption}</td>
                            <td>{c.event_id} — {c.event_title}</td>
                            <td><span className={`pill ${c.action === "CANCELLED" ? "bad" : "warn"}`}>{c.action}</span></td>
                            <td>{c.detail}</td>
                            <td>{c.budget_delta >= 0 ? "+" : ""}₹{c.budget_delta.toLocaleString("en-IN")}</td>
                            <td>{c.attendance_impact}</td>
                          </tr>
                        ))
                      ) : (
                        <tr><td colSpan={7} style={{ color: "var(--muted)" }}>No disruptions injected yet.</td></tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {activeTab === "resources" && (
              <div className="card">
                <div className="card-head"><span>Venues &amp; Unassigned Volunteers</span></div>
                <div className="table-wrap">
                  <table>
                    <thead><tr><th>ID</th><th>Name</th><th>Capacity</th><th>Setup Cost</th><th>Status</th></tr></thead>
                    <tbody>
                      {visibleVenues.map((v) => (
                        <tr key={v.id}>
                          <td className="mono">{v.id}</td>
                          <td>{v.name}</td>
                          <td>{v.capacity}</td>
                          <td>₹{v.cost.toLocaleString("en-IN")}</td>
                          <td><span className={`pill ${v.open ? "ok" : "bad"}`}>{v.open ? "OPEN" : "CLOSED"}</span></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="card-body">
                  <div style={{ fontWeight: 600, fontSize: "0.84rem", marginBottom: 4 }}>Unassigned Volunteers</div>
                  <div className="mono" style={{ color: "var(--muted)" }}>
                    {unassigned.length ? unassigned.map((v) => `${v.id} (${v.skill})`).join(", ") : "All 50 volunteers assigned."}
                  </div>
                </div>
              </div>
            )}
          </section>
        </div>

        <footer className="console-footer mono">
          <span>THE CRISIS MANAGER / FESTIVAL OPERATIONS</span>
          <span>RECOVERY SNAPSHOT · {MODE_LABELS[state.mode].toUpperCase()}</span>
        </footer>
      </div>
    </>
  );
}
