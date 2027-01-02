# SOFTWARE-RENDERING-ACCELERATION-LAB-001 — experimental / Draft / HOLD

## Selection and results

PR #7 is an independent donor from instrumented PR #5 commit `6411963e37bcfe6dccbb51a844449921f3b35374`, tree `8b260d8ee3ff92d9039c06cd511304e2c122327b`. Qualified application/export: `9e60b19b0c59b3f363de97ababd26ba246593dde`, tree `26b8e2f1d4e2a6888247de1c3f6c5296db5aa41d`. The evidence-only successor commit is not the tested export identity. No mainline merge, public evaluator replacement, or edits to the concurrent camera branch.

See [machine-readable continuation manifest](software-rendering-continuation-001.json) for exact source, report/footage links, rounded measurements, adverse evidence and outstanding job statuses. Raw full-precision measurements are in each linked report and job log. Same-runner fresh-context pairs are not deterministic replay. At snapshot 30 paired jobs passed execution/measurement checks; 2 jobs remain outstanding. Passing does not mean every optimisation improved performance.

| Comparison | Reference draws/s | Candidate draws/s | Change |
|---|---:|---:|---:|
| shadows | 6.83 | 11.29 | 65.2% |
| scale | 9.76 | 10.81 | 10.8% |
| lighting | 8.92 | 10.12 | 13.5% |
| fast | 10.56 | 12.79 | 21.1% |
| lab-smoke-a | 8.22 | 11.24 | 36.8% |
| lab-smoke-b | 6.73 | 7.86 | 16.8% |
| lab-smoke-c | 7.23 | 10.45 | 44.6% |
| firefox | 35.52 | 44.76 | 26% |
| aim | 6.0376 | 8.0661 | 33.6% |
| camera | 8.3504 | 10.2534 | 22.8% |
| excavation | 8.6544 | 11.7625 | 35.9% |
| record-overhead | 13.0291 | 13.4399 | 3.15% |
| telemetry-overhead | 8.4688 | 9.2838 | 9.62% |
| batch-idle | 13.152 | 14.678 | 11.6% |
| batch-smoke | 7.2828 | 8.2365 | 13.1% |
| batch-firefox | 46.7381 | 50.9034 | 8.91% |
| batch-excavation | 7.933 | 7.81585 | -1.48% |
| ff-full-scale | 54.677 | 59.0076 | 7.92% |
| ff-threequarters | 57.6136 | 52.49 | -8.89% |
| ff-375 | 47.5385 | 51.7095 | 8.77% |
| ff-quarter | 58.5641 | 58.6542 | 0.154% |
| ff-nearest | 50.7475 | 54.4614 | 7.32% |
| ff-vertex | 47.036 | 46.617 | -0.89% |
| chromium-vertex | See reports | See reports | -5.69% |
| ff-audio | See reports | See reports | 4.67% |
| chromium-hud | See reports | See reports | 32.61% |
| chromium-minimal | See reports | See reports | 34.35% |
| ff-flight | 23.626381 | 36.499053 | 54.4843% |
| ff-high-telemetry | 41.9197177 | 42.0086705 | 0.212198% |

Shadow removal is the largest isolated Stage 1 improvement (341→129 draw calls); batching combines 97 rigid placeholder instances into six material batches, 129→38 stationary calls with the same 11,480 primitives. The strongest recorded smoke reached 50.90 draws/s in Firefox, 19 ms median/26 ms p95, 99.69% real-time progression. Firefox flight improved from 23.63 to 36.50 draws/s, ratio 0.99875. Firefox 60 Hz supplemental telemetry camera comparison is effectively tied with normal 20 Hz (41.92 vs 42.01 draws/s). Chromium excavation improved 35.9% with Laboratory and regressed 1.5% with batching; retain adverse evidence. Full-scale Firefox stationary reached 59.01 draws/s; no monotonic resolution relationship. No universal optimum established. Vertex lighting adverse in both browsers. HUD-hidden and world-hidden diagnostic specimens are not usable evaluators; HUD hiding does not eliminate all preparation costs.

## Profiles and operation

Standard remains default. K cycles Standard / Fast / Laboratory; L cycles full / 75 / 50 / 37.5 / 25% world scale. Standard restores original settings. Runtime selection is nonpersistent, with no world respawn.

| Profile | Default world scale | Shadows | Rim | Special |
|---|---:|---|---|---|
| standard | 1 | Original | Original | Reference |
| fast | 0.75 | Off | Original | Full HUD |
| laboratory | 0.5 | Off | Off | Full HUD, same physical geometry |
| laboratory-batched | 0.5 | Off | Off | Optional rigid placeholder hull batching |
| shadows-off | 1 | Off | Original | Isolation |
| half-scale | 0.5 | Original | Original | Isolation |
| single-light | 1 | Original | Off | Isolation |
| laboratory-vertex | 0.5 | Off | Off | Optional per-vertex lighting |
| laboratory-nearest | 0.5 | Off | Off | Nearest scale filtering |
| laboratory-audio-off | 0.5 | Off | Off | Stops procedural synthesis |
| diagnostic-hud-hidden | 0.5 | Off | Off | Diagnostic only |
| diagnostic-minimal | 0.5 | Off | Off | No world/HUD draw; not usable visual gameplay |

Serve the exact exported site's HTTP entry point with `?render=laboratory-batched&scale=0.5&measure=1&telemetry=normal`. Use the existing lab server and export setup, not file://. Original 5 Hz read-only observer remains; supplemental telemetry off/low/normal/high = 0/5/20/60 Hz nominal; off can reduce shot receipt coverage. The original physical tick rate and gameplay authority remain unchanged.

## Reproduction and measurement boundary

Use each exact stage workflow source, not evidence-only successor. Build: `python tools/astromecha/package_web.py --output /tmp/render-export --cache /tmp/astromecha-toolchain`. Install pinned Playwright and browser dependencies as in `.github/workflows/astromecha-render-lab.yml`. Pilot flags: --site, --source, --export-run, --browser, --scenario, --output, --video, --record, --render-profile, --render-scale, --render-telemetry (consult --help and exact workflow). Analyse via render_metrics.py on each report directory and matched reference/candidate pair; existing analyse.py and instrumented_analysis.py retained.

Draw-completion cadence is not unique displayed FPS or GPU completion. Browser rAF is separate. Recordings reviewed are 1280×720 encoded at 25 FPS, not sped up. Internal framebuffer dimensions not independently measured: viewport scale readback, unchanged logical viewport and 1280×720 WebGL output recorded. Different browser jobs and runner CPU samples preclude a same-machine causal backend comparison. Real-time ratio is physical ticks advanced / nominal frequency / elapsed wall time. Input-to-display latency remains uncalibrated.

## Fidelity and qualification

Nine native suites, 572 checks, zero failures, including 39 new render-profile checks. Eight browser switching checkpoints passed per engine, spawn generation remained 1. Synchronous checks preserve physical mass/inertia, transforms, velocities, collision geometry/count, muzzle, camera, physics rate, 3×3 ray grid and oriented hull triangle/material multiset; Standard restoration checked. Batching restricted to built-in rigid direct hull children, excludes articulated tool, hardpoints, dynamic effects and external art. Stage 3 asteroid_body.gd change is visual material creation only; optional shader setting, no change to mass/collision/geometry authority.

Chromium aiming same 19 fragments and 2,387,930.53125 kg detached in both profiles; 28 vs 26 shots, same-collider projected p95 ~0.000061 px. Excavation 28 shots both, 19 vs 15 fragments, 1,881,925.1875 vs 1,201,520.5 kg detached; max destruction 11.6 vs 12.2 ms, very small relative mass-conservation residuals. Same-collider p95 zero, Laboratory maximum 1.0638 px. Asynchronous inputs, unequal trajectories, no exact dynamic replay equivalence. Camera scenario did not actually fire due out-of-arc inhibition. Firefox both profiles receive trusted locked movement [20,38] for requested [20,-5]; this existing calibration defect blocks quantitative Firefox precision aiming until resolved.

Visual review of extracted frames/contact sheets for stationary, smoke, batched, excavation and camera confirms silhouette, articulation, reticle, physical fragments, HUD and scene structure retained. Reduced shadow/rim cues, softer edges and smaller objects less crisp. Independent asynchronous screenshots differ in positions. No exact image equivalence or validated unique-frame claim.

## Mission 002 handoff

Use stage 4 donor. Stage 1 minimal presentation donor is available separately if conflicts warrant it. Stage 2 optional batching; stage 3 isolation extensions. Review exact diff against current camera branch: primary integration files presentation/astromecha/render_lab.gd, flight_hud.gd, mecha_visual.gd, scenes/astromecha/asteroid_run.gd and web_observer.gd, asteroid_body.gd visual material creation, web shell, lab tools and qualification tests. Preserve Mission 002 camera/control logic; don't transplant old implementation. Re-run native suites, actual profile switching, matched tick input, projection, orbit/tether/align/aim/flight/excavation/stress on integrated exact source. Firefox calibration must precede precision aiming measurements. Default owner-facing profile remains Standard. Performance-oriented automated visual evaluation: Firefox laboratory-batched half-scale normal telemetry; use unbatched where destruction throughput regresses. Test full-scale in ordinary recorded play. Dedicated CPU rasteriser not justified now. Prioritise HUD cost, calibration, full-budget debris, latency and actual unique-frame measurement. No public preview deployed or selected evaluator replaced.

## Evidence and remaining work

- Stage 1: [run 49027139274](https://github.com/techrote/astromecha/actions/runs/49027139274), commit `fe70b82a74d6e211495c9d9f0336c90c15f818a8`, tree `c5c05d611eef1f080e7a28933fd94991b76c6713`.
- Stage 2: [run 49027970163](https://github.com/techrote/astromecha/actions/runs/49027970163), commit `be4f637d307321bc80e341925219c237b0c10ec6`, tree `5d8bda10d7d9a6462bf1886a0ace8964c453bb0e`.
- Stage 3: [run 49028558852](https://github.com/techrote/astromecha/actions/runs/49028558852), commit `ab1739297e15b2f3feb8f385a13e2720d800ec16`, tree `9152684847e7918293e2bbf9174d64fed6ef9e34`.
- Stage 4: [run 49029196557](https://github.com/techrote/astromecha/actions/runs/49029196557), commit `9e60b19b0c59b3f363de97ababd26ba246593dde`, tree `26b8e2f1d4e2a6888247de1c3f6c5296db5aa41d`.
- [Qualified Web export](https://github.com/techrote/astromecha/actions/runs/49029196557/artifacts/16640355789), 41,745,905 bytes, SHA-256 `3b5b41558a8bb0c3848d982b4eac934d0da52ceedc845deef90bb1e539b35348`, all 367 manifest payloads independently verified.
- [Batched Firefox reports](https://github.com/techrote/astromecha/actions/runs/49027970163/artifacts/16639307995) and [footage](https://github.com/techrote/astromecha/actions/runs/49027970163/artifacts/16639412836).
- [Native qualification](https://github.com/techrote/astromecha/actions/runs/49029196557/artifacts/16640491007).

Pending at snapshot:
- paired (ff-combined, combined, firefox, laboratory, standard, true, true, normal, normal, true, 0...: in_progress ([job](https://github.com/techrote/astromecha/actions/runs/49028558852/job/150807078969))
- paired (ff-excavation, excavation, firefox, laboratory, standard, true, true, normal, normal, fal...: in_progress ([job](https://github.com/techrote/astromecha/actions/runs/49028558852/job/150807080224))

- Firefox trusted pointer-lock movement discrepancy
- Matched physics-tick dynamic aiming/destruction replay
- Full 96-fragment browser stress performance
- Repeat Firefox gameplay across runners and full-scale/batched settings
- Actual unique displayed frames and input-to-display latency; 25fps encoded capture is not engine cadence
- Internal framebuffer dimensions not independently measured; scale setting readback and 1280x720 output verified
- HUD preparation cost and independently selectable diagnostic/CV overlay
- No same-runner cross-browser causal comparison
- No dedicated CPU rasteriser; current evidence does not warrant replacing renderer
- No public preview deployment; selected public evaluator untouched
- Mission 002 integration and retest

This is an evidence-qualified partial research delivery, not full desired mission closure.
