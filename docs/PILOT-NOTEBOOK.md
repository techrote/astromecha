# ASTROMECHA pilot notebook

Field notes from DevRig foreground practice, 17 December 2026. These are piloting aids for the game and starting points for the next drill, not universal flight envelopes.

## Which number to fly

| Objective | Read first | Control to reach for |
|---|---|---|
| Stop moving through the field | World speed | **Brake to world rest** |
| Stay alongside drifting debris | Relative speed to the locked body | **Match locked body**, then adjust position separately |
| Make a close approach | Surface clearance and signed closing speed | Short pulses, then explicitly remove closure well outside contact |
| Cut around a rock | Centre range, radial closing and lateral travel | Slow partial arc, with room to coast out |
| Make one positional correction | Start-frame plane, plus axial coast | **Planar step** for side/up; cancel axial drift separately |

**Hull heading, aim and travel are three different things.** Turning the hull doesn't turn your existing velocity. Aim can stay on an asteroid while the ship moves sideways; follow the travel marker, not the hull nose. Positive closing means the range is shrinking. Zero closing alone does not imply a match: you may still be sweeping sideways. The observation script splits relative motion into radial closing and transverse speed. The panel's lock readout is from object centre; the aiming HUD can report distance to its surface.

## Manual habits worth keeping

- **Acro for learning inertia; Assisted when you need help damping.** With the main engine off, start at a 0.75 s RCS pulse. Observe the new relative speed after release, wait briefly, then counterpulse on the same axis. Do not use the world velocity alone to judge a pulse around moving debris.
- **Shift is a main-engine latch, not a hold.** E/D change the setpoint. Use deliberately short burns and check actual output; the displayed setpoint is not thrust. There is no reverse main engine. To deal with axial drift, turn and burn back against the actual velocity, or use the autopilot's brake. For small transverse errors, counterpulses avoid turning the mining face away.
- **STOP is not a brake.** It releases movement demand immediately; stored motion and thruster spool-down remain. Pause freezes the evaluator, but resume won't restart the old action. Use the proven mouse **STOP / SAFE** on the DevRig; the synthetic key callback is not proof of real Windows key delivery.
- **Pick a short arc before a full lap.** Lock the body; use its centre distance and keep room for buildings, rubble and the exit. Start with 15–45° at about 3–4 m/s in the industrial loadout. At arc completion the craft can still be moving tangentially at the requested speed. Make the next decision explicitly: coast into empty space, brake to world rest, match the target, or resume manual flight. Don't command two maneuvers at once.
- **Treat aiming and mining as separate jobs.** During the arc, click to aim and use the separate manual FIRE. Watch the gimbal and muzzle path before clicking; the lock is a movement reference, not a promise the next shot will hit. In one visible reverse arc, an explicit shot detached a 521.9 t chunk without interrupting tracking; the movement script never fired on its own.
- **A planar step is not position hold.** The percent now uses projected in-plane error. Signed axial displacement is separate: in the earlier industrial +3 m trial the result was +2.963 m sideways with +0.213 m axial coast.

## Repeatable practice ladder

1. **Pulse and counterpulse.** Open the drill below and start co-moving. Keep the engine off. Try one up pulse, coast, and counterpulse down. On the visible balanced run a 0.75 s pair moved relative speed **0.11 → 0.50 → 0.11 m/s**. The separation did not reset: the pulses cancel velocity change, not the move already made. Repeat on the side axis; compare Acro with Assisted rather than mixing modes mid-pair.
2. **Drifting target vs inertial rest.** Use the cyan-beacon drill. First brake to world rest, then match the locked body. Compare both speeds and closing sign. A low relative speed should make it easier to plan the next move, not be mistaken for a permanent position tether. Repeat with a negative beacon speed for the mirror case. Both signs were tested on the balanced loadout, not all axes or loadouts.
3. **Approach and stop outside contact.** Pick a wide unobstructed line and a stand-off point. At 4 m/s, the earlier industrial retro trial needed about **31 m** of world displacement and **11.5 s** to reach about 0.11 m/s, including a 6.9 s turn-before-burn delay. Use that as a conservative cue to begin braking earlier in that setup, not a universal threshold. Compare with the roughly 0.84 m lateral-only stop after a much smaller 0.59 m/s pulse. Practice with low speed first and note any wall, moving target or lag.
4. **Partial orbit and manual mining.** Do a horizontal 15° or a vertical 10° slice, coast out, then select the correct braking frame. Trace the moving aim and fire one explicit shot only when the HUD says it is in arc. For later qualification repeat in both directions, record range min/max and drift at exit, and try successive arcs with different normals rather than mistaking one planar circle for full sphere coverage.

## Launch and review the moving-reference drill

On the DevRig, launch **Play ASTROMECHA Moving Reference Drill.cmd** beside the Autopilot Eval launcher. It starts a separate visible scene, paused. From a checkout, run the project's Godot executable without headless mode:

```
godot --path . --script res://tests/astromecha/moving_reference_drill.gd -- --beacon-speed=1.5
```

The fixture places a balanced loadout and the cyan beacon in an empty sector, seeds both with the same velocity **once**, and never writes velocities again. Beacon magnitude can be 0.5–3.0 m/s, with either sign. Use **Open Mouse Flight Panel → Autopilot routines**. Click the cyan sphere, then **Lock aimed body**. Compare **Brake to world rest** and **Match locked body**, in that order, without firing.

The Windows launcher writes `moving-reference-drill.log` next to itself (use a different `--log-file` per run if comparing them). The logging format prints paired `PILOT_DRILL start` and `outcome` records. `python tools/astromecha/flight_drill_score.py <log>` tests the comparison on those records and rejects malformed or inconsistent ones. Keep the raw log when comparing attempts. The score establishes the specific comoving → world brake → match contrast, not general navigation or automatic collision avoidance.

| Visible at +1.50 m/s beacon speed | World speed, m/s | Relative speed, m/s | Duration |
|---|---:|---:|---:|
| Already comoving | 1.500 | 0.000 | — |
| Brake to world rest | 0.102 | 1.415 | 4.20 s |
| Match locked body | 1.544 | 0.113 | 6.25 s |
| Repeat Match within tolerance | 1.544 | 0.113 | 0.52 s |

A separate visible **−2.00 m/s** mirror run also passed: world brake **0.102 world / 1.912 relative** in **4.78 s**, then body match **1.995 world / 0.116 relative** in **5.58 s**. Neither drill fired a shot. The parser accepted both visible comparisons and two incomplete controls, and refused five malformed mutations. Physical keyboard takeover still needs a foreground trial.

### Log the next flight

Record: build + profile + mode; body and frame; initial world/relative/closing speeds; maneuver, commands and duration; min clearance and final world/relative/closing; stop cause and what worked. If you can't see a number, mark it unmeasured. Keep aborted trials and state whether the movement was manual, panel-run or a scripted fixture. The fastest run is only useful if it leaves room to stop.

## Stand-off follow-up

Use the [visible RCS stand-off practice](STAND-OFF-PRACTICE.md) for a bounded approach after matching. Do not chain off an abort even when the HUD appears close to the desired range. The [flight-director design](FLIGHT-DIRECTOR.md) records the planned shared queue and future proposal-only planner adapter.
