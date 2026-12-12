# Camera analysis tools and reproduction

These files analyze retained observations or run explicitly labelled diagnostic fixtures. They do not expose control APIs to the browser pilot. Published application code, preserved tests and the analytical sweep remain in Git; `SOURCE-REFERENCES.json` gives immutable source URLs. Candidate C is `1fcaeac3b59176b02feb6256f53124c91bdf7beb`.

## Portable report analyses

Python 3 with NumPy, SciPy and Matplotlib is sufficient for these scripts. Outputs must be written into an existing writable directory; the sphere/lateral scripts also create their output parent. Pass the extracted original Actions report directory, not a derived summary alone. The source commit and raw `run.json` SHA-256 are taken from the supplied data. Retrieval receipts are optional; without one the analysis leaves the artifact URL absent. Source, stream integrity and video-sync files remain authoritative.

```sh
python source/analyse-tumble-report.py REPORT_DIR output/tumble.json
python source/analyse-obstruction-pause-report.py REPORT_DIR output/recovery.json
python source/analyse-sphere-complete.py REPORT_DIR output/sphere.json
python source/analyse-lateral-lock-comparison.py BEFORE_REPORT AFTER_REPORT output/lateral.json
```

| Tool | Required data and scenario contract | Output and limits |
|---|---|---|
| `analyse-tumble-report.py` | `run.json`, `sync-validation.json`; first admitted R is the severe-tumble acquisition | JSON and PNG. Distinct controller frame identities; world-vector quaternion derivatives. Wall-clock observations and effective integrator delta `min(step_delta_s, 0.25)` remain separate. Integrator derivatives require consecutive process states. Older absent deltas remain unavailable. Exact lock compares matching rendered hull pose. |
| `analyse-obstruction-pause-report.py` | `run.json`, `sync-validation.json`; named `obstruction-approach`, `obstruction-recovered`, `elastic-before-pause` checkpoints; M key77 opens/closes pause afterwards | JSON and `.series.json`. Actual versus nominal displacement, spring state, bounds and reset counters; immediate camera states around actual M receipts. Independent first-resume critical-spring prediction assumes the recorded omega1/zeta1 stress configuration. Do not apply unchanged to other spring settings. |
| `analyse-sphere-complete.py` | `run.json`; named `sphere-start`, `vertical-360`, `vertical-persist`, `vertical-repeated`, `horizontal-360`, `independent-camera-roll`, `physical-hull-roll`; admitted RMB and Q events | JSON and PNG. Reconstructs 0.003 rad/game-pixel local increments; excludes equal-timestamp input/state ties. This is the Mission002 bounded-stroke sequence, not a generic arbitrary-orbit analyzer. |
| `analyse-lateral-lock-comparison.py` | Each `run.json` and `characterisation-summary.json`; first D→R stress activation, matching report schema | JSON and PNG. Local lateral camera-minus-nominal state around R; intended height transition is separate. Expects exact lock within the initial 1.5 s window, so use only the original A/B transition scenario, not C severe tumbling. |

The sphere/lateral scripts were originally campaign-relative recipes. Their retained versions now take explicit input/output paths and derive source metadata from the data. Scenario semantics are still deliberately narrow. `analyse-tumble-acquisition.py` is an archived historical combination of native/browser analyses with local stage paths and hashes; use the portable report analyzer for new browser reports. Do not treat an old script's hardcoded stage path as new provenance.

## Native same-pose obstruction replay

`native/camera-obstruction-recorded-input.json.gz` contains all 5,643 retained input poses. Its uncompressed SHA-256 is `fafd6399ad127123aeef8cd061f3be16c5d0288a4b50ee5b49e28cf612cd1bb9`. This is enough to reproduce the diagnostic without guessing the original extraction. It contains the recorded craft simulation time, hull pose/velocity, requested orbit quaternion, camera rest/follow settings and original actual camera position.

Prepare a fresh source-matched staged application using the repository's normal staging tools, actual Godot4.7.2-stable and Rapier3D0.36.1 addon. Use one isolated stage and one isolated user-data directory per source/probe. Example, after assigning the three paths explicitly:

```sh
gzip -dc native/camera-obstruction-recorded-input.json.gz > "$STAGED_APP/camera-obstruction-recorded-input.json"
cp source/camera_obstruction_replay.gd "$STAGED_APP/camera_obstruction_replay.gd"
XDG_DATA_HOME="$PROBE_DATA_DIR" "$GODOT_ENGINE" --headless --path "$STAGED_APP" --script res://camera_obstruction_replay.gd
```

The probe writes `camera-obstruction-replay.json` into the staged application. Preserve it with the checkout commit/tree, exact controller hash and full engine/backend log. Run separate stages at B and C; do not overwrite one original report. The historical corrected native replay used the reviewed sliding/recovery controller before angular acquisition and the read-only delta field were added; its scope/hash are preserved in the correction receipt.

This fixture prescribes recorded render hull/orbit poses into actual seeded Rapier geometry. It is **not ordinary-input gameplay**. It uses field seed1701, standard layout, viewport1920×1080, camera FOV64°, near0.18 m and interpolation settings matching the rig. Physics advances to the recorded craft simulation tick before each camera update. Native/Web floating-point and contact-phase differences remain; do not demand bit-identical trajectories or confuse close peak agreement with all-sample agreement. A conservative authored mesh/tool envelope and one hull-centre ray are visibility proxies.

```sh
gzip -dc native/camera-obstruction-replay-old.json.gz > output/old.json
gzip -dc native/camera-obstruction-replay-slide.json.gz > output/corrected.json
python source/plot-obstruction-replay.py output/old.json output/corrected.json output/replay.png
```

## Other retained native probes

`camera_pause_probe.gd` sends real rig D/Escape input with finite Rapier actuators after spawn, under explicit omega1/3D stress settings. `camera_reset_path_probe.gd` prescribes a 3 m presentation offset next to a known narrow wall to test resets and releases. The latter is a synthetic geometry fixture, not an ordinary flight sequence. Each writes its named `res://` JSON output into the staged application and must use isolated `XDG_DATA_HOME` so menu persistence cannot alter another probe's preferences.

`camera_tumble_probe.gd` preserves the original B probe: ordinary native Q spin-up until physical angular speed exceeds1.8 rad/s, R, B recovery, coast. Its original `source` string is a historical fixture tag, not a runtime attestation. `camera_tumble_probe_observed.gd` is the actual later probe with cached camera frame/time and angular controller observations plus an optional output filename after `--`. It labels the B foundation and modified camera separately. The definitive source identity is the staged file hash recorded in receipts, not a stale embedded fixture label.

The retained 30/60/120 Hz datasets used a fixed process rate and default60 Hz physics. Their simulated camera time is process-frame identity divided by the chosen rate; accelerated native wall time is not the integration clock. Physics callbacks can repeat the same camera state, so deduplicate by cached camera frame identity before derivatives. Compare cached lock error or matching rendered hull state, not a current physics pose against a prior rendered pose. These probes never set spacecraft orientation/velocity after the initial spawn; the obstruction replay is the separately labelled prescribed-state exception.

## Packaging and adverse custody

The complete original browser archives and unaltered recordings remain in their direct Actions artifacts. This compact package contains analysis products, independent diagnostic tools, compressed native traces, source references and retained failed-fixture logs. Failed archive extraction, distorted pointer delivery and source/fixture merge mistakes are distinguished from application defects. `manifest.json` hashes every packaged file except itself. No final runtime change was made during packaging.
