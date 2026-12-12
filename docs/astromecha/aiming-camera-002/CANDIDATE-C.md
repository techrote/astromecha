# Candidate C — corrections from recorded gameplay

Experimental / Draft / HOLD. Candidate C is a separately exported successor to
application B, `7d584370ed3580b4ab5fafafabbdf17489a0415f`. Its exact identity comes
from the export's source manifest and the current [research PR6](https://github.com/techrote/astromecha/pull/6).
Embedded evidence describes the build-time state; subsequent browser and native
qualification is linked from that PR and the current repository continuation file.

## Why another candidate

The broad B campaign exercised both browsers, all alignment modes, full orbit,
three tether models, repeated radial following, precision excavation, severe
tumble and more than four minutes of combined gameplay. It also found defects
that a successful ordinary-flight script did not expose:

- Pause/resume erased elastic displacement instead of continuing the paused state.
- An ordinary camera reset bypassed the previous-camera path sweep.
- A lateral obstruction could trap the camera while orbit continued, losing the craft.
- Removing an obstruction could restore a 2.2 m offset in one frame.
- Shortest-arc lock acquisition could abruptly reverse angular velocity during a severe tumble.
- Camera-state and hull-heading hints overlapped, while the tool could display
  `RECHARGING 0.0 s` when articulation actually inhibited firing.

## Correction contracts

Pause clears unsafe control activation while preserving camera position, spring
displacement and relative velocity. Paused time does not advance the spring.
Ordinary resets and model changes retain the actual camera-path sweep. A true
craft teleport is a separately named lifecycle exception, not a general reset bypass.

The camera follows up to three measured contact tangents when its direct path
is blocked. Its clearance sphere and actual path remain tested against Rapier
geometry. Obstruction recovery transports deliberate nominal motion and limits
the restoration component to 6 m/s. This limit is not a global camera-speed cap:
deliberate orbit, hull movement and immediate collision-safe shortening have
different roles. Obstruction offset and spring offset are recorded separately.

The HUD labels hull **heading** explicitly and puts its hint below the camera-state
line. It reports articulation and off-view inhibition separately from real cooldown.
Web diagnostics/capture reminders use J/P.

R acquisition now uses a bounded angular-velocity state, with a 2.5 rad/s target
speed cap and 3 rad/s² acceleration bound. A previously faster deliberate free
orbit decelerates into that envelope instead of being instantaneously clipped.
Substeps are at most 1/120 s. The exact geometric handoff requires compatible
pose and angular rate and a bounded final-frame rate change; merely crossing
the desired attitude no longer means lock has been acquired. A hull tumbling
above acquisition authority may remain ACQUIRING until it slows. Once exact
lock is acquired, the camera follows actual hull orientation without these
acquisition caps. Free view remains immediately available through R or RMB.

The finite hull-alignment controller, physical propulsion, Rapier authority,
tool muzzle/recoil and asteroid custody are unchanged from B. Free camera
attitude remains independent; collision handling never rotates the view or
applies physical force to the craft.

## Qualification boundary

Prescribed-pose replay is a causal diagnostic. It does not replace ordinary-input
browser gameplay. The final campaign repeats the known obstruction route before
and after correction, observes pause continuity, replays severe-tumble R and
F+R, repeats combined gameplay and records 1080p precision/HUD evidence.
The exact source, results and residual limitations belong in the final continuation
manifest. No public selection or mainline merge is authorized by this candidate.
