# ASTROMECHA flight director: next interface

**Decision, 17 December 2026:** build the flight director and shared local toolkit before drones or camera changes. It should work for a person editing a queue and for a future optional English-language planner. The flight loops stay in the game. [The first local queue is implemented and visibly tested](FLIGHT-DIRECTOR-QUEUE.md). This document still describes the longer-term interface; there is no API connection.

## First useful loop: in-process player queue

1. Start with **match reference → RCS stand-off → short arc → match reference**. The player locks the body and sets centre distances, speed, direction/plane and timeouts. Show the distinction between centre range and actual surface clearance before arming. Without obstacle sensing, do not mark a leg safe merely from centre range.
2. Preview target, units, current admission problem, and what each leg does on transition. Version 1 runs one leg at a time and waits for **Continue** between legs. That gives the human a clean moment to re-aim or edit the next leg. A later queue mode can advance only inside a user-armed envelope, after verifying actual terminal conditions for that particular leg.
3. Use the exact same local admission and command path as the existing routines. A leg success requires its measured terminal result. A cut, failure, timeout, lost reference, collision/clearance failure, manual override or focus loss disarms the queue and clears old demand. A neutral command is not a stop in space; display current relative motion separately, and never auto-advance on a neutral command alone.
4. Permit adding/reordering/editing pending legs without touching the active leg. An active interruption is a distinct operation with its own outcome and explicit re-arm. No implicit retries from an old reference or across a respawn. Mine/aim remain separate inputs, and no firing or tool toggles belong in this queue.

### Draft command and observation contract

| Record | Required fields / purpose |
|---|---|
| Proposal | Schema version, intent ID, expected queue revision, observation tick, ship generation, target handle plus target-lock revision, typed maneuver, explicit SI params, deadline/lease, on-failure hold policy |
| Admission receipt | Accepted or refused, queue revision, checked tick, reason, actual bounded parameters; repeat of the same ID is idempotent, not a second maneuver |
| Observation | Simulation tick and time, current frame and basis, ship identity/generation, target identity/revision, world and relative velocity, centre range, surface clearance when available, signed closing and transverse speeds, current leg/phase, remaining limits, latest command receipt and manual ownership |
| Terminal result | Outcome and reason, final relative speed/range, clearance or unknown, peak closing and actual movement, neutral command admitted or not, optional screenshot ID from the same capture boundary. Keep finished, refused, cut, and actively braked distinct. |

No scripts, shell commands, absolute desktop paths, credentials, free-text opcodes or arbitrary scene/object access in a proposal. If an observation is stale, or target/generation/revision changes, refuse the proposal; model input cannot override admission. Separate a hard **STOP / SAFE** from **Brake to world rest** and **Match locked body**; the latter two are powered moves, not automatic fallback policy.

### Future optional English + Terra planning

- Start offline with a small English-to-proposal replay corpus. Test ambiguous “stop,” “go closer,” a locked target changing between observation and proposal, invalid numeric values, duplicate proposals, and an interruption while a proposal is outstanding. Show “brake in world space or match the target?” if the frame is unclear.
- Begin with a **proposal-only**, explicitly enabled adapter. It sends a concise validated game-state snapshot plus occasional game-viewport screenshots at transitions, unfamiliar geometry or user request. Stamp images with generation/tick and reject stale use. No desktop screenshots. Numbers are authoritative for distance, closing, and completion; screenshots are context for visual ambiguity, not permission or a substitute for telemetry.
- Keep native physics/control running locally at its normal tick even if the model or network disappears. Read telemetry at a modest display cadence; ask the planner on changes or explicit request, not on every physics tick. “Near real time” here means event-driven revisions on the scale of a maneuver, not model-driven thruster pulses. Benchmark end-to-end planning and observed correction latency before making performance claims.
- If the user subsequently opts into API use, keep the key outside the game, scope the bridge to local game intents and provenance only, require a session arming envelope and explicit cost cap, and check available model/usage settings at that time. No automatic credit assumption, arbitrary executable steps, account/security changes or external control in the current increment.

### Next implementation gate

The manual-Continue route, stale target refusal and STOP are now demonstrated. Next, add a read-only outcome snapshot and an offline English-to-proposal fixture. Expose drift at each handoff. Consider automatic advance only after a separate visible acceptance pass proves the measured entry conditions and the user chooses to arm it. Keep Terra and camera features off in that tranche.

### Optional flight view and numerical readout

In **Flight Console → Experimental Space Camera**, choose **Cinematic soft follow** under **Camera following**. It uses the existing collision-checked 3D tether with a critically damped 2 rad/s response, slowly brings the craft's nose around in the view, and leads modestly when the craft is already moving forward. It doesn't copy hull roll. Hold RMB to orbit manually; auto-follow resumes two seconds after release. T (or legacy R) still requests the existing exact hull lock. Tether distance and maximum lag remain adjustable. Camera-relative controls, if selected, continue to use the current camera axes.

Separately enable **World vector / orientation readout**. POS and VEL are the hull body's world XYZ position (m) and velocity (m/s), not distances to the selected asteroid or interpolated camera samples. NOSE and HULL UP are the unit direction vectors that define hull attitude. Readout is hidden while Help or the Console overlays the same area.

Both options default off and work in ordinary and scripted flight. For a one-run scripted presentation, append `--cinematic-camera --flight-readout` to the game's user arguments (after Godot's `--`; for example `godot --path . -- --cinematic-camera --flight-readout`). These launch flags do not alter the saved preferences unless you change the corresponding options in the Console. No Flight Director motion, queue, mining or command authority changes.
