# Autopilot Routines (experimental)

In the Windows evaluator: **Flight Console → Open Mouse Flight Panel → Autopilot routines**. Normal keyboard flight is unchanged. The routines are session-only; the game does not launch one on opening, focus return, or resume.

- **Circle / arc:** click the asteroid in the scene, then **Lock aimed body**. A fresh camera ray and the actual tool ray must agree; an occluded, misaligned or stale target is not used. **Use range** copies the current centre distance into Radius. Choose angle, speed and direction; try a short angle at first. Both a world-horizontal and one world-vertical plane are offered. An arbitrary plane is supported by the local script API; neither UI option provides continuous sphere coverage.
- **Planar step:** set side (positive is starboard) and up offsets in metres. The hull keeps its heading and only the lateral/vertical thrusters move it. It is not a three-axis position hold: existing fore/aft coast remains within the routine's guard, and the routine aborts if it leaves that guard.
- **Cancel drift:** zeroes velocity, not position, using lateral thrust and, where needed, turning before a forward burn. The panel does not automatically call it after another routine.
- **STOP / SAFE** cuts the command without silently braking. A flight-key event, leaving the panel, pausing, losing focus, grip, invalid reference or timeout also relinquishes movement. Spool-down and inertia still apply. No automatic firing, pathfinding or collision avoidance. **FIRE (manual)** allows an explicit shot while the routine is active without giving up maneuver control.

## Shared local entry point

Use `start_flight_routine(kind, options, reference)` and `get_flight_routine()` on the local player rig in an opted-in ESDF mouse flight session (Acro or Assisted). `stop_flight_routine()` issues the neutral cutoff. The script is not an external control port. Callers may pass an explicit `Vector3` point or rigid body for an arc, a world `Vector3` velocity or moving rigid body for a match, or no reference for the planar step. Step options include `offset_m: Vector2`, `speed_m_s` and `timeout_s`; see the [movement toolkit](MOVEMENT-TOOLKIT.md) for the other maneuver parameters. Only one routine owns the controls at once; attempts to start a second are rejected. The normal single ship input loop admits each command. Fixed-point arcs are testable without a live asteroid. Starting a size mismatch or approaching across a large distance is deliberately out of scope.

## DevRig qualification, 17 Dec 2026

Godot 4.7.2 with native Rapier3D 0.36.1, industrial loadout. Before the final display polish, the automated scene/panel probe passed **33 checks** and the existing mouse panel probe passed **16**. The scene probe covers an A→B stale-hit contrast, out-of-range refusal, single ownership, completion and explicit braking handoff, timeout, pause/resume, focus callback, flight-key callback, stale body and lost reference. Its 25° fixed-point arc exited at 4.01 m/s; match reduced this to 0.112 m/s. The next +3 m step reached +2.963 m sideways with 0.213 m axial coast. No shots in the probe.

The separate foreground evaluator verified real mouse clicks, a completed 3 m step, out-of-range refusal, STOP in motion, a real Anvil 15° horizontal arc at ~185 m and explicit drift cancellation from ~4.0 to ~0.1 m/s. After the display polish, **Use range** populated the radius, a 10° reverse vertical Anvil arc completed in 19.4 s, a single manual tool shot detached one chunk (521.9 t) without interrupting tracking, and pause/resume showed Safety Cut with no restart. The evaluated session was left paused. Physical keyboard confirmation remains open: the remote F-key attempt did not cancel the visible run, even though the injected game input-event probe passes. Use STOP for the verified mouse path. No browser, controller or other loadout qualification.

The branch includes a reproducible scene probe at `tests/astromecha/autopilot_panel_probe.gd`. No mainline merge.

## Follow-up: explicit velocity frames

The previous Cancel Drift button is now **Brake to world rest**; its behavior is unchanged. **Match locked body** is a separate action, disabled without a valid reference. The panel displays world speed and, when locked, relative speed. Planar progress now excludes axial drift, which is displayed independently. See the [pilot notebook and runnable drill](PILOT-NOTEBOOK.md) for visible measured examples.
