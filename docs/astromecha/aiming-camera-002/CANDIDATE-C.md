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


## Completed source-matched replay

Selected application `1fcaeac3b59176b02feb6256f53124c91bdf7beb`, tree
`28621f3150e9044d3559a5d19d42cdc5f2b5df98`, completed the final five-job Firefox
campaign [49033592524](https://github.com/techrote/astromecha/actions/runs/49033592524).
Every final report/footage pair and comparison artifact was retrieved and hash-verified.
The raw archives reconcile all arrays, stream totals and terminal workload coverage,
with zero dropped samples or unexplained gaps. All observed physical rows retain
ordinary-input pilot authority with automation/aim overrides disabled.

- Paired obstruction/pause: C has zero unprojectable centres/cropped model envelopes,
  compared with 835/1,590 in the old application. Collision-safe shortening remains.
  Actual paths/hosts differ; the separately retained 5,643-pose native replay is the
  controlled causal fixture.
- Pause: old spring displacement disappears with reset counter 6→7; C retains 4→4,
  and its 9.231 mm resumed step agrees with an independent spring calculation to 6.87e-9 m.
- Severe-tumble R: exact acquisition 7.002 s; recorded integrator-time camera rates
  respect the 2.5 rad/s and 3 rad/s² acquisition limits within numerical tolerance.
  Original elapsed-pacing footage retains remaining presentation frame variation.
- Combined gameplay: 269.1167 s actual simulation, 41 shots / 25 physical hits;
  every hit collider corresponds and every miss has empty camera/muzzle rays.
  There are no framing/clearance failures in this session.
- 1080p precision: 122.9667 s, 24 shots / 23 physical hits, all hit correspondences
  match; max projected impact-to-request error 0.0000863 logical px. Three retained
  material-anchor hits succeed. The actual final HUD verifies corrected reasons.

[Exact C native qualification](https://github.com/techrote/astromecha/actions/runs/49033592495)
passes 644 source checks on Windows and Linux, 26 extracted ordinary-product checks
and 9 extracted debris-stress checks per platform. Headless/native and hosted
browser evidence do not establish subjective owner comfort or TITAN RTX rendering
acceptance. The final C targeted replay is Firefox-only; cross-browser alignment
and independence evidence remains explicitly attributed to application B.
