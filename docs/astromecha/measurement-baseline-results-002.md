# Mission 002 — executed baseline measurement review

**Experimental / Draft / HOLD.** This report covers the three matched-baseline
jobs in [run 49025505744](https://github.com/techrote/astromecha/actions/runs/49025505744).
It is not the complete camera/tether qualification. The public evaluator is
unchanged. The adjacent JSON records exact source identities, archived artifact
hashes, corrected analytical results and remaining uncertainty.

## Provenance and actual execution

| Role | Application commit | Application tree | Browser / runner CPU |
| --- | --- | --- | --- |
| Owner-tested historical export | `a00f12ead806594a924a041309519d0175f00865` | `daf1df79c5fc4e35c578b319a3876f22b6d2a4e4` | Firefox 162 / AMD EPYC 9V45 |
| Instrumented historical interaction | `816b75099bdc54089ccfd51d8979886b6f2e4904` | `b4893e9d97b3b00ff20a025410eca66ce4537268` | Firefox 162 / Intel Xeon 6975P-C |
| Experimental controls/camera | `0d7805f0cce7bf6e66636f949ca3e6e4ccf55f26` | `53775c41896ae1145ae8a2c498c5d997566f4817` | Firefox 162 / AMD EPYC 7763 |

All three ordinary-input scripts completed on the expected Rapier application,
seed 1701 and initial spacecraft position `(0,0,45)`. Instrumented reference
tree identity matches local reference `9cd58a7`; the publication commit identity
is separately recorded. Laboratory source was `0d7805f0` for all three jobs.
Actions used real browser keyboard/mouse input; no automation or aim override
was observed in either high-rate sample stream.

The jobs used different hardware and accumulated different amounts of simulation
time during input calls and screenshots. Their requested scenario is matched;
their trajectories and wall timings are not deterministic replays. In addition,
R deliberately has different semantics in the historical and candidate products.
These jobs cannot establish a causal renderer or instrumentation speed ratio.

| Role | Compact reports | Continuous original/converted footage |
| --- | --- | --- |
| Historical | [Reports](https://github.com/techrote/astromecha/actions/runs/49025505744/artifacts/16638950989) | [Footage](https://github.com/techrote/astromecha/actions/runs/49025505744/artifacts/16638826223) |
| Instrumented reference | [Reports](https://github.com/techrote/astromecha/actions/runs/49025505744/artifacts/16638523564) | [Footage](https://github.com/techrote/astromecha/actions/runs/49025505744/artifacts/16638533365) |
| Candidate | [Reports](https://github.com/techrote/astromecha/actions/runs/49025505744/artifacts/16638592309) | [Footage](https://github.com/techrote/astromecha/actions/runs/49025505744/artifacts/16639001947) |

Archives were retrieved and SHA-256 checked. Their original data remains intact.
The corrected analysis described below is retained separately as
`highrate-summary-corrected.json` and summarized in this report's companion JSON.

## Sampling, clocks and uncertainty

| Measurement | Instrumented reference | Candidate |
| --- | ---: | ---: |
| Physics observations | 2,674 | 2,929 |
| Post-draw render observations | 1,720 | 1,229 |
| Physics observations per simulated second | 60.000 | 60.000 |
| Physics observations per wall second, full stream including startup | 56.730 | 55.491 |
| Physics observations per wall second, after ordinary pilot armed | 59.853 | 59.707 |
| Render observations per wall second, after ordinary pilot armed | 38.726 | 25.233 |
| Missing tick identities in this sample span | 0 | 0 |
| Observer / browser buffer drops | 0 / 0 | 0 / 0 |
| Observed timestamp grid, engine and browser | 1 ms / 1 ms | 1 ms / 1 ms |
| Median synchronous bridge bracket | 1 ms | 2 ms |
| Median batch encoding time | 2 ms | 5 ms |

Render frequency is measured from `RenderingServer.frame_post_draw`, not from
the configured physics rate, the 5 Hz pilot observer or the encoded 25 fps video.
Physics callbacks sometimes share the same quantized wall timestamp as the
engine catches up. Simulation-time spacing remains one 1/60-second tick. This
is why derivatives of physical orientation use simulation time or the directly
observed physical angular velocity, rather than treating catch-up wall intervals
as a physical timestep.

The Firefox records lie on a 1 ms timestamp grid. A reported zero-microsecond
sample cost therefore means unresolved cost below that grid, **not zero cost**.
The original clock analysis produced a zero-width intersection of quantized
clock brackets. Correction `bf25ac2` preserves that raw interval and expands
the interpretation conservatively by one observed grid step for each clock.
The candidate's browser-minus-engine offset is therefore reported as
**2210–2214 ms**, rather than claiming an exact 2212 ms correspondence. The
reference's corresponding interval is 1318–1322 ms. These are inferred record
grids, not certified hardware-clock precision.

The candidate video contains 656 distinct decoded visible timecodes; the
reference contains 511. The current conservative browser/video correspondence
uncertainty is approximately **218 ms** and **195 ms**, respectively, including
observed residual, the 100 ms marker interval and the 40 ms encoded-frame
interval. The marker establishes a visible time relationship, not game-canvas
scanout or frame-accurate synchronization. Use engine event/render observations
for short latency measurements; these videos do not resolve sub-frame latency.

## Independent aiming, input and physical receipts

Before any firing/recoil in the candidate, observed mouse motion in **manual,
assisted and precision** modes produced exactly zero requested rotation command,
zero physical angular velocity, and zero camera/hull quaternion change in all
examined samples. Each mode contains three actual engine mouse-motion events.
There were 137 manual, 182 assisted and 119 precision samples in these
pre-recoil windows. The instrumented historical interaction also remained
independent under the corresponding observed inputs.

Across 12 eligible ordinary aiming event windows in each instrumented product,
the observed cursor agrees with scaled `InputEventMouseMotion.relative`, mouse
sensitivity, inversion and per-event clamping to within **0.000005 Godot viewport
pixels**. That is floating-point correspondence inside the input-to-cursor path;
it does not imply subpixel physical display precision. Godot's observed logical
viewport is 1920×1080, while the browser/recording uses a smaller canvas.
`screen_relative`, trusted DOM movement and logical `relative` are retained
separately instead of comparing unscaled pixel units.

The first scripted movement requested `(30,-10)` CSS pixels but Firefox delivered
trusted movement `(30,+75)` in all three jobs. Subsequent requested motions
matched their delivered DOM deltas in this small workload. The **85-pixel initial
vertical discrepancy** is retained as a pointer-capture/pilot delivery defect;
the game accurately integrated the actual admitted deltas. It prevents calling
the first requested movement a calibrated stimulus. Later pilot correction must
be demonstrated through another ordinary-input run.

An earlier uncaptured startup movement had no corresponding reticle change.
Including it as pending input manufactured a 1.684-second first-response interval.
Correction `bf25ac2` excludes input before the observed armed pilot state and adds
capture/arming/menu metadata to future engine events. The raw startup event and
excluded-event count remain retained.

For the candidate's 12 admitted aiming events, engine input callback to changed
HUD reticle state observed at `frame_post_draw` measured **32–47 ms**, median
**35.5 ms**, on this hosted Firefox run. The clock grid is 1 ms; a conservative
two-timestamp quantization allowance is approximately 2 ms. This is an
engine-input-to-render-observation measurement, **not input-to-photon latency**.
The reference records only the latest physical tool-request screen position,
rather than the new direct HUD-reticle state, so its 21–26 ms first-event values
are not an identical latency endpoint and must not be ranked against the
candidate as a gameplay latency regression.

Both instrumented products admitted two physical shots and reported two actual
hits, with no out-of-arc shot receipts. The candidate's two completed impact
receipts project onto the requested cursor with zero reported viewport-pixel
error. This uses the completed receipt's impact position, not the predicted
intersection or a shot count. Two central hits are a narrow validation; they
do not qualify moving debris, occluded aiming, long ranges or articulation-limit
accuracy. The historical instrumented specimen lacks the new direct completed
projection field; its null measurement remains null.

The candidate's observed F-held acquisition began on the next physics tick,
3 ms after the engine key event on this clock, and released on the next tick,
1 ms after key-up. Starting at approximately 6.92° error, alignment first fell
below 1° after 1.120 wall seconds and below 0.1° after 2.682 seconds. These are
one held-acquisition example, not toggle/focus or antipodal qualification.

After R acquisition, 630 candidate render observations had an independently
computed camera-versus-interpolated-hull quaternion error no larger than
0.000004°. The camera's own lock-error field was also zero. Conservative model
bounds remained inside the viewport; no obstruction or collision events occurred
in this baseline subset. Combined F+R, tumbling, full-sphere orbit and tether
comparisons require their dedicated campaigns.

## Overhead and remaining work

Batch encoding, bridge transfer and individual observer costs are separately
recorded. Their sum is still not a complete rendering/recording overhead study.
The candidate's larger telemetry and different hardware make cross-job timing
ratios especially unsuitable as a causal cost estimate. Matched enabled/disabled
high-rate and recorded/unrecorded cases on the same runner remain necessary.
Disabling `lab=1` removes high-rate collection; it does not remove the original
low-frequency observer or the tool snapshot assignments, and should be described
as a high-rate-disabled control.

The next analysis pass should prioritize the corrected pointer-capture stimulus,
same-runner overhead, all-mode repeats across browsers, toggle/manual/focus
transitions, combined F+R stability, completed impacts during movement, and
framing/obstruction evidence for the elastic camera candidates. Automated data
cannot select the owner's preferred feeling or establish human comfort.
