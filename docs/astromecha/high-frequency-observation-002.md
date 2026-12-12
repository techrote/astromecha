# High-frequency observation 002 — measurement contract

The owner-tested application remains `a00f12ead806594a924a041309519d0175f00865`.
The observation donor is PR 5, `6411963e37bcfe6dccbb51a844449921f3b35374`.
Mission 002 separates the following clocks and never presents them as equivalent:

| Stream | Clock / phase | Meaning |
| --- | --- | --- |
| Browser events | `performance.now()` at capture-listener entry, plus the original `event.timeStamp` | Trusted browser input arrival; dispatch time is not inferred from pilot request time. |
| Engine input | `Time.get_ticks_usec()`, physics tick and process frame in `_input` | Engine observation of an input event; sequence matching is analytical, not a claimed shared event ID. |
| Physics | Each nonpaused physics tick, observer priority 10000 | Post-command scene observation. Rig commands and current physical pose can straddle the solver's integration boundary; admission tick is retained. |
| Simulation | Accumulated nonpaused physics delta; craft actuator elapsed time separately | Simulation duration, independent of wall time and frame frequency. |
| Render | `RenderingServer.frame_post_draw`, process frame, rendered frame, engine microseconds | Actual engine render callback and latest camera/tool state; not display scanout or encoded video PTS. |
| Browser presentation | Every `requestAnimationFrame` callback, RAF timestamp and callback arrival | Browser callback cadence; may differ from engine render and video encoding cadence. |
| Video | Encoded frame PTS recovered independently | Must be calibrated against the visible marker; page creation alone is not frame synchronization. |

## Opt-in operation

Use `?lab=1` for high-frequency observation and `?lab=1&lab_sync=1` for the
visible timecode. `?lab=0` leaves the historical low-frequency pilot observer and
focus-loss handling operational, with high-rate callbacks and archive disabled.
These query parameters select observation only. They expose no gameplay command.
The ordinary pilot remains keyboard/mouse only.

The dedicated `lab_observer.gd` buffers data in Godot and transfers one JSON batch
approximately every 200 ms of engine wall time. There is no per-tick JavaScript
serialization or per-tick boundary call. Physics and render buffers are bounded
at 1024 records each, event buffers at 2048; every rejected record increments an
explicit stream counter. Browser archives are also bounded with explicit drops.
Batch encoding and bridge time, browser parsing time and per-sample observer cost
are reported. These costs are not a substitute for matched overhead experiments.

## Geometry, events and authority

Physical pose, angular velocity, requested rotation, local requested/delivered
force and torque, tool muzzle/rays, projected physical intersection and commanded
cursor are recorded independently. A predicted ray intersection is distinct from
a completed `tool.fired` signal receipt. The observer connects the existing tool
signal without modifying admission, recoil or destruction. Body enter/exit
signals provide collision events; contact impulse and contact-point fields are
explicitly null because these signals do not contain solver contact receipts.
The observer does not enable additional contact reporting.

Camera records include full quaternions, all three basis vectors, interpolated
hull pose, hull-relative quaternion and projected hull centre. Experimental
camera state and alignment state are copied only when their observation methods
exist. Baseline unavailable fields remain null. Model bounds remain null rather
than substituting a made-up craft size. Physics samples contain the latest camera
pose; only the render stream represents the engine's post-render phase.

## Clock and video calibration

Each synchronous batch transfer returns the browser monotonic timestamp taken
at callback entry. The engine samples monotonic time immediately before and
after this call, providing an interval containing that browser observation.
Pairs arrive in the following batch. Derive offset intervals and drift from
these actual pairs; do not assume the two clocks have the same origin.

The optional marker is an independently decodable 16-bit counter with text,
updated every 100 ms from browser monotonic time. Its bottom-right position,
bit rectangles, counter, callback timestamp and RAF sequence are retained.
Decode actual recorded frames and associate each observed counter with its
recorded browser update. The frame interval containing a transition provides
an empirical correspondence interval, with extra uncertainty from asynchronous
DOM/canvas composition. The marker does not prove game canvas scanout occurred
in the same callback. A 25 fps encoder cannot establish 60 Hz frame precision.

## Outstanding experimental validation

The initial commit is a measurement implementation, not qualified results.
Required campaign evidence includes achieved tick/render cadence and gaps,
event-to-reticle response with timing bounds, actual marker decoding, matched
instrumented/uninstrumented and recorded/unrecorded runs, and source-matched
tool geometry observations. Preserve all failures and uncertainty in reports.
