# ASTROMECHA — aiming and camera characterisation 002

**Experimental / Draft / HOLD.** The delivered research candidate preserves independent aiming, physical hull attitude, travel direction and camera orientation. No mainline merge or public-evaluator selection was performed by this mission.

**Selected experimental application:** `1fcaeac3b59176b02feb6256f53124c91bdf7beb`

**Tree:** `28621f3150e9044d3559a5d19d42cdc5f2b5df98`

**Research branch:** `research/aiming-and-camera-characterisation-002`

**Draft PR:** <https://github.com/techrote/astromecha/pull/6>

A later documentation-only head does not replace this tested application identity. The [continuation manifest](continuation.json) records source lineage, campaign outcomes, exact artifact identities and unresolved scope.

## Owner evaluator

| Product | Source-matched Actions artifact |
|---|---|
| Windows portable | [C Windows evaluator](https://github.com/techrote/astromecha/actions/runs/49033592495/artifacts/16641777085) |
| Web export | [C Web evaluator](https://github.com/techrote/astromecha/actions/runs/49033592524/artifacts/16641568509) |
| Linux portable | [C Linux evaluator](https://github.com/techrote/astromecha/actions/runs/49033592495/artifacts/16641413497) |

Windows: fully extract the product and run `ASTROMECHA/000PLAY.bat`. Web: serve the artifact's `site/` directory over ordinary HTTP, for example `python -m http.server 8000 --bind 127.0.0.1 --directory site`, then open `http://127.0.0.1:8000/`. Inspect the displayed identity and `build.json` before evaluation. A separate C public preview was not deployed; the selected public pointer was not changed.

The owner-tested public reference is `a00f12ead806594a924a041309519d0175f00865`, tree `daf1df79c5fc4e35c578b319a3876f22b6d2a4e4`. The live evaluation URL redirected to this exact source at intake on 12 December 2026. The cloud intake browser lacked WebGL2; that source check is not gameplay evidence. Recorded gameplay came from actual hosted Playwright browsers.

## Controls and reference configuration

| Input | Behaviour |
|---|---|
| Mouse | Independent physical tool aiming |
| F | Hold alignment by default; optional press-to-toggle preference |
| G / LMB | Change tool / request a physical shot |
| Arrows; Q/E | Finite-actuator hull pitch/yaw; hull roll |
| RMB and mouse | Persistent local-axis quaternion orbit through the entire sphere |
| RMB + Q/E | Independent camera roll, without simultaneous keyboard hull roll |
| R | Acquire full hull attitude/straight-astern geometry; unlock preserves view |
| Wheel | Tether rest distance, unless optional wheel-throttle mode is selected |
| M on Web; Esc natively | Pause and complete flight console |

Manual attitude input and deliberate orbit cancel alignment and require a fresh F action. Focus loss, pause, recovery and input rearming clear unsafe alignment activation. Keyboard echoes do not repeatedly toggle. Saved preferences do not restore an active latch or camera lock. The HUD shows actual alignment activation separately from FREE VIEW, ACQUIRING LOCK and HULL LOCKED.

F+R retains one world-space point; deliberate mouse movement retargets it. The reticle reprojects the same point that the physical muzzle requests. Occluding material still receives the first intersection. Off-view retained aim inhibits firing explicitly. The camera never applies force to the craft. Main propulsion remains hull-forward; trim reference is explicit. The inherited startup trim preference is Camera axes, while physical attitude controls remain hull-relative.

Use **F Hold, FREE VIEW, Rigid reference and 24 m rest distance** as the first research reference. Compare **Radial elastic tether, response 2 rad/s, damping ratio 1, maximum displacement 3 m, rest distance 24 m**. The stored initial response is 3.5 rad/s; select 2 explicitly for this proposed comparison. Rigid remains startup default. This configuration does not recreate the historical clamped orbit; exact historical source/export is preserved separately.

## Evidence-driven corrections

The mission performed implement → ordinary-input record → visual/telemetry inspection → correction → replay, rather than treating unit tests as gameplay acceptance.

- Manual F alignment originally oscillated. Finite-RCS rate damping changed the median final-five-second angular error of a 20-second browser hold from 17.23° to 0.00567°. Native causal comparisons retain assisted/precision response arrays unchanged.
- Moving from 3D following into R originally erased lateral displacement in one frame. An explicit half-second acquisition preserves spring state and smoothly removes lateral offset before claiming exact astern lock.
- The original obstruction route trapped a clear camera endpoint while desired orbit continued, losing the craft. Tangent sliding, actual-path sweeps and bounded recovery restored framing on the paired C replay: zero unprojectable centres/cropped envelopes, compared with 835/1,590 in the paired old run. Remaining obstruction shortening is retained; this is not universal silhouette-occlusion qualification.
- Pause originally erased elastic state. C preserves it; the resumed 9.231 mm change matches an independent spring prediction to 6.9e-9 m. Ordinary resets retain the previous-camera sweep.
- Severe-tumble R acquisition originally reversed angular direction abruptly. Bounded second-order acquisition removed that reversal in the actual C replay, reaching exact lock after 7.002 s versus 3.421 s in the earlier adverse run. Acquisition limits do not cap physical hull rotation after exact lock.
- Heading and lock labels overlapped, and articulation inhibition misleadingly displayed zero cooldown. C separates those labels and shows the actual OUT OF ARC reason. Dense world labels and top-edge reticle overlap remain readability concerns.

## Qualification and interpretation

[Exact C Windows/Linux qualification](https://github.com/techrote/astromecha/actions/runs/49033592495): **644 source checks per platform, 26 extracted ordinary-application checks and nine extracted debris-stress checks**. Both products were executed after extraction into paths with spaces, using actual Rapier. These are headless qualification results, not TITAN RTX visual or owner comfort acceptance.

[B broad campaign](https://github.com/techrote/astromecha/actions/runs/49029761842) completed all 13 gameplay jobs, a settings canary and eight balanced stationary observation/recording controls. Scientific adverse findings remain despite green job completion. Actual all-mode independent aiming and the alignment-state workload were repeated in Firefox and Chromium. The complete sphere run measured 567° vertical, 1,134° repeated vertical and 567° horizontal orbit; both former poles were crossed without hull commands or an inversion reset.

[C focused campaign](https://github.com/techrote/astromecha/actions/runs/49033592524) completed five gameplay jobs plus the canary: paired old/corrected obstruction and pause, severe tumble/F+R, extended combined gameplay and 1080p precision with an articulation-HUD tail. Actual C firing inhibition is independently observed in the combined workload. These final camera replays used Firefox. Detailed physical durations, actual hit receipts and archive-integrity results are in the continuation manifest and retained reports; old schedule labels are not measured duration.

All collected archives distinguish input, physics, actual post-draw and video clocks. Physics targets 60 Hz; post-draw cadence depends on browser/host/render load. Video is not assumed frame accurate. Original continuous recordings and failed/partial runs are retained separately from simulation-resampled comparison clips. Every artifact was retrieved and hash-verified before being counted as delivered evidence.

Read the [high-frequency observation contract](../high-frequency-observation-002.md), [analytical spring study](camera-design-and-sweep.md), [recorded alignment/transition refinements](recorded-refinements.md) and [candidate C correction contracts](CANDIDATE-C.md). The laboratory uses ordinary keyboard/mouse input; read-only telemetry does not expose pose/velocity/tool overrides.

## Scope retained for owner assessment and Mission 003

Radial following has the strongest initial comparison evidence: repeated peaks about 0.726/0.721 m, no lateral spring offset and about 3.17/3.15 logical-pixel craft displacement. The 3D option adds about 0.120 m lateral offset; its moving-fire qualification is narrower. Clean runs show no camera attitude coupling. Actual burn impulses differ, and strict coast-settling windows are censored, so browser comparisons are not force-matched optimizations or comfort scores.

Exact astern geometry can hide a central target behind the hull. Long empty-space fallbacks demonstrate stable F+R control, not successful target acquisition. Some ordinary firing misses were verified empty camera/muzzle rays, not silent aim redirection. A comprehensive autonomous pilot, moving-fragment pursuit, additional obstruction geometries, collision-induced locked-camera behavior, camera-relative attitude controls and subjective comfort remain future scope.

Mission 003 should improve state-driven ordinary-input exploration, action-exposure matching, physical target/occluder tracking and recovery from failed navigation. Keep the work specific to ASTROMECHA and use owner feedback to select camera feel. Do not merge, replace the public evaluator or generalize the laboratory merely because these research workflows completed.
