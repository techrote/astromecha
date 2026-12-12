# CPU rendering acceleration 001 — experimental / HOLD

Exact intake: instrumented PR #5 commit 6411963e37bcfe6dccbb51a844449921f3b35374, tree 8b260d8ee3ff92d9039c06cd511304e2c122327b. Original public evaluator remains unchanged. No modifications to physics, camera, aim, geometry, destruction, tool or actuator code. No custom renderer. The existing root Viewport retains its 2D coordinate space; 3D buffer scaling is a requested and read-back engine setting, not yet independently verified buffer dimensions. Profile selection is non-persistent and reversible. K cycles Standard, Fast and Laboratory; L cycles full / 75 / 50 / 37.5 / 25% world scale. Standard restores original settings on selection. The console documents both keys. URL parameters (at launch) render=standard|fast|laboratory|shadows-off|half-scale|single-light, scale=1|0.75|0.5|0.375|0.25, measure=1, telemetry=off|low|high (normal default = 20 Hz). These are presentation/observation settings, not commands to the physical simulation.

| Profile | Scale | Key shadows | Rim |
|---|---:|---|---|
| Standard | 100% original | original | original |
| shadows-off | 100% | off | original |
| half-scale | 50% | original | original |
| single-light | 100% | original | off |
| Fast | 75% | off | original |
| Laboratory | 50% | off | off |

Initial profiles do not change mesh/material topology, shader, HUD, starfield preference or audio. The single-light test isolates removal of the rim light, not a material-shader optimisation. Additional vertex shading, batching, audio/HUD isolation, and dedicated CPU rasteriser are deferred until measurement. No diagnostic overlays beyond retained instrumentation. Camera ray check compares origin/direction at a 3x3 screen grid immediately before/after setting application; it does not replace matched asynchronous aiming tests. Existing 60Hz tick authority and read-only observer remain intact. Low telemetry is 5Hz physics sample stride (plus original 5Hz observer); high is nominal 60Hz; off disables the supplemental samples only. For low/high/off, shot receipt completeness may differ. Draw completion timing is CPU-side engine callback cadence, not unique displayed frames or GPU time. Browser rAF cadence is separate; video encoding cadence is not a frame-rate measurement. Browser renderer identification attempts to inspect the actual WebGL context (may be masked).

Stage 1 runs existing ordinary scenarios and a 20s stationary window, matched Standard vs candidate on the same runner, with fresh browser contexts and source-matched export. See workflow; all jobs experimental. Do not select or merge until exact export, measured speedup, physical and aiming evidence and visual review are complete.
