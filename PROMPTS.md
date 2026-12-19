# AI Prompt & Engineering Log (`PROMPTS.md`)

**Hackathon:** Klymb Vibe Code Hackathon — Problem 3: *The Crisis Manager*  
**Team:** `S73KW6`

## 1. Problem Decomposition Prompt
> "Design a deterministic constraint-satisfaction & disruption-repair engine for a 5,000-attendee college festival (50 volunteers, 10 venues, 30 events, ₹5,00,000 budget). It must lock `COMPLETED` events, process sequential disruptions (`VENUE_CLOSE`, `SPEAKER_CANCEL`, `SPONSOR_WITHDRAW`, `VOLUNTEER_DROP`), re-pack upcoming events by priority and attendance-per-rupee, and verify 0 invariant violations after every step."

## 2. Iterative Calibration & Verification Prompts
- **Budget Calibration:** Initial per-event + per-venue costs exceeded ₹5L when packing all 30 events (only 13/30 fit). Tuned venue setup costs (`₹2,000–₹12,000`) and event production costs (`₹3,000–₹24,000`) so all 30 events fit cleanly at `₹4,32,000` (`₹68,000` reserve) initially, leaving realistic slack before disruptions hit.
- **Disruption Test Cases (`tests/test_crisis_manager.py`):**
  1. Initial feasible plan (`30/30` active, `0` invariant violations).
  2. Compound closure of 2 major venues (`V01` + `V02`), verifying `COMPLETED` events remain fixed and zero upcoming events land in closed venues.
  3. `SPEAKER_CANCEL` + `₹2,50,000` `SPONSOR_WITHDRAW`, verifying graceful priority-based trimming within the reduced budget.
  4. Guard against cancelling already `COMPLETED` events (`ValueError`).

## 3. Live Interactive UI Prompt
> "Build a self-contained static web simulator (`web/index.html`) running the exact same deterministic solver in the browser with live KPI cards, 0-violation invariant badge, one-click 'Close 2 Major Venues' and 'Full Compound Crisis' demos, Schedule table, Change Log & Impact diff view, and JSON export."

## 4. Optimization & UX Upgrade Prompt (Iteration 2)
> "Add (1) a swap/displacement rescue pass to save large-capacity events when major venues close, (2) volunteer shift-load balancing across all 50 staff while protecting COMPLETED event assignments from VOLUNTEER_DROP, (3) a natural-language crisis parser (`Main Auditorium and V02 closed, sponsor cut 1.2L`), and (4) a 5×10 Timetable Matrix + Before/After retention banner + custom JSON loader."

## 5. Three-Tier Recovery & Benchmark Prompt (Iteration 3)
> "Model three explicit recovery tiers: `hard_cap` (cancel-only), `strict_capped` (default, no new venues, lossless swap + `SCHEDULED_REDUCED` capped-entry with `min_viable_fraction=0.35`), and `recovery_tent` (Emergency Overflow Marquee `V11` with `1,200` cap at `₹15,000/slot`). Track `skill_mismatches` explicitly, verify `retained_attendance <= venue.capacity` in all modes, and render a live 3-tier benchmark table side-by-side."

## 6. Priority-Dominance, ≥50% Retention & Test Suite Prompt (Iteration 4)
> "Fix `E25` (P10) vs `E20` (P9) ordering using priority-dominance + largest-attendance-first tie-break so both P10 events are saved in Tier 1. Add `events_saved_50pct` (`≥50%` retention), a Tent Rent Trade-Off table (`₹5k–₹25k/slot` with `₹25k` reserve), rubric-mapped `README.md`, and 9 unit tests covering SHA-256 determinism, cascading disruptions, exact budget equality, reserve enforcement, and `COMPLETED` rejection."

## 7. React 18 + Vite Migration & Figma Responsive Alignment (Iteration 5)
> "Migrate the web frontend to React 18 + Vite (`web/src/App.jsx`, `web/src/solver/crisisManager.js`, `web/src/styles.css`) preserving 100% parity with the Python solver. Align layout, KPI cards, 2×2 tinted Before/After impact tiles, and all 6 responsive breakpoints (`1440px`, `1280px`, `1024px`, `768px`, `390px`, `320px`) with the Figma Operations Command Console (`figctl` node `2:2` / `2:13` / `2:1990`)."
