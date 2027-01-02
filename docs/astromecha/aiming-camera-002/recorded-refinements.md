# Evidence-led corrections after the first recorded candidate

The first experimental candidate is `0d7805f0cce7bf6e66636f949ca3e6e4ccf55f26`.
Its original recordings, raw telemetry and adverse results remain intact in
[the first campaign](https://github.com/techrote/astromecha/actions/runs/49025505744).
The corrected candidate is tested separately; it is not a replacement of the public evaluator.

## Manual alignment response

A finite-actuator, real-Rapier response experiment exposed sustained oscillation
in Manual mode: the old proportional alignment request controlled torque without
supplying damping. After 20 seconds its remaining error was 15.5343 degrees and
angular speed 0.37837 rad/s. The bounded correction supplies proportional/derivative
commands through the same existing RCS, only while explicit alignment is active
and the existing braking controller is not responsible. It does not assign pose
or velocity. F release restores manual coasting immediately.

The matched corrected response ends at 0.005974 degrees and 0.000230 rad/s.
Assisted, Precision and assisted near-antipode response samples are byte-identical
between these isolated runs. This establishes a native control improvement,
not browser qualification or human acceptance. The second campaign records the
old and corrected products through ordinary keyboard/mouse input. The raw
compressed response arrays, comparison plot, summary and receipt accompany this
report; the experimental script remains in tests/astromecha/alignment_characterisation.gd.

## HUD semantics observed in actual footage

At 32.9–33.6 seconds of the candidate baseline recording, the persistent state
became HULL LOCKED while a transient ACQUIRING LOCK banner lingered. The transient
notice now says Hull lock requested; the persistent HUD alone reports acquisition
and achieved geometry. Ordinary RMB orbit also incorrectly displayed an alignment
interruption when no alignment had been active. It now reports interruption only
when an actual hold/latch/active request was cancelled.

The same frames showed native F1/ESC hints inside the Web evaluator. Web HUD and
console hints now use H, M, J, P and V for their browser-safe bindings. Native
bindings are unchanged. These are presentation and state-reporting corrections.

## Laboratory defects exposed by the first recordings

Firefox's first pointer-capture movement differed from the requested movement by
85 CSS pixels vertically; later delivered deltas matched. The pilot now retains a
logged ordinary-input calibration outside the timed workload. Actual delivered
DOM and engine events remain the authority for input accuracy. A 1920×1080 logical
Godot viewport must be mapped to the 1280×678 CSS canvas, not confused with its
backing dimensions; UI and physical target projection use that observed mapping.

Large sequential end-of-run transfers allowed the game to continue after the
last measured state, leaving an unmeasured collision in the original video's tail.
The corrected runner retains final workload state, pauses through ordinary M,
and collects one atomic read-only snapshot of the observation buffers. Original
footage and tail remain adverse evidence. Video synchronization uncertainty is
measured from visible markers; no frame-accurate claim is made.

## Physical test isolation correction

The first new native manual-response regression accidentally spawned its second
world before deleting the first. Overlapping craft/geometry generated real
collisions and a failed response. The fixture now retires the previous world
before the independent trial. The corrected development suite passes 34 checks;
exact committed Windows/Linux package qualification is a separate CI result.
