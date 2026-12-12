# Gameplay laboratory 001 — executed evidence / Draft HOLD

## Disposition
Operational initial laboratory; no merge, evaluator replacement, or production promotion. Actual browser execution and scripted trusted keyboard/mouse input on immutable original export, then separate read-only instrumented build. All full, replay, and final instrumented matrix jobs succeeded. Script completion is not a universal gameplay or comfort qualification.

Application: `a00f12ead806594a924a041309519d0175f00865`, tree `daf1df79c5fc4e35c578b319a3876f22b6d2a4e4`, [original export](https://github.com/techrote/astromecha/actions/runs/49010184552/artifacts/16632181732), archive SHA-256 `395154925f8c4ca2fb80ac12a990998e0dc605d5bc58ae044f38f57f1064c6f7`. Historical artifact naming UNQUALIFIED preserved; original browser qualification passed. Newer Web failures remain in run 49012670554.

## Actual full campaign
Run [49020445466](https://github.com/techrote/astromecha/actions/runs/49020445466), laboratory `860fc3b0789de562acfc7b716c0e12a68e4225e1`, tree `fd79483b9c75c0571f4f575f23482e21e5911e15`. Six successful Chromium scenarios, 13m17.4s recorded. 1280x720, 25 encoded fps, software rendering requested. 105 admitted shots, 91 field impacts, 9,004.1 t detached, 68 fragments across independent fields. All footage and reports retrieved; MP4 decode and contact-sheet visual review completed, not manual play. 1249 runner seconds, 193111029 compressed artifact bytes; no billing assertion.
| Scenario | Reports | Footage |
|---|---|---|
| smoke | [Reports](https://github.com/techrote/astromecha/actions/runs/49020445466/artifacts/16636676938) | [Footage](https://github.com/techrote/astromecha/actions/runs/49020445466/artifacts/16636741695) |
| flight | [Reports](https://github.com/techrote/astromecha/actions/runs/49020445466/artifacts/16636621458) | [Footage](https://github.com/techrote/astromecha/actions/runs/49020445466/artifacts/16636402318) |
| aim | [Reports](https://github.com/techrote/astromecha/actions/runs/49020445466/artifacts/16637000078) | [Footage](https://github.com/techrote/astromecha/actions/runs/49020445466/artifacts/16635999054) |
| camera | [Reports](https://github.com/techrote/astromecha/actions/runs/49020445466/artifacts/16636920942) | [Footage](https://github.com/techrote/astromecha/actions/runs/49020445466/artifacts/16636044533) |
| excavation | [Reports](https://github.com/techrote/astromecha/actions/runs/49020445466/artifacts/16636198321) | [Footage](https://github.com/techrote/astromecha/actions/runs/49020445466/artifacts/16635624642) |
| combined | [Reports](https://github.com/techrote/astromecha/actions/runs/49020445466/artifacts/16636378079) | [Footage](https://github.com/techrote/astromecha/actions/runs/49020445466/artifacts/16636268260) |

The 5 Hz observer measures states, not exact shot/contact receipts. Forward-vector rotation cannot observe roll. Burn peak speed exceeded requested 2 m/s (5.46) and 7 m/s (10.77); 5 Hz observation, action overhead and finite thrust response not isolated. No obstacle clearance guarantee. Camera orbit persisted, recentered, and 123.80-degree hull-forward rotation left camera forward unchanged. Camera recoil phase admitted no shots. Time mapping uses monotonic clock pair relative to page creation; not calibrated to exact video PTS.

## Replay campaign
Run [49021663051](https://github.com/techrote/astromecha/actions/runs/49021663051), laboratory `12758598f1a0156e3df2aab5898bd82ca27fd1f2`, tree `ff7a740a297a4a7dfa361635d288a09ecf9232fc`, plan plus four jobs succeeded. 524 runner seconds. Same seed 1701; same requested actions are not deterministic physical replay. Repeated aim 27 shots/22 impacts but detached 1834176.156 kg versus 2874040.6875 kg. Recorded smoke repeated 3 shots/3 hits and 668433.375 kg; unrecorded smoke also 3/3 with different travelled distance and peak speed. CPU models vary, so recording effect is not isolated. Firefox smoke ran and recorded 24.68s, 2/2, but first locked motion +43 px vertical error: requested (20,-5), trusted actual (20,38).
| Scenario | Reports | Footage |
|---|---|---|
| smoke-repeat-recorded | [Reports](https://github.com/techrote/astromecha/actions/runs/49021663051/artifacts/16636812579) | [Footage](https://github.com/techrote/astromecha/actions/runs/49021663051/artifacts/16637325854) |
| smoke-repeat-unrecorded | [Reports](https://github.com/techrote/astromecha/actions/runs/49021663051/artifacts/16636694439) | Disabled |
| aim-repeat-recorded | [Reports](https://github.com/techrote/astromecha/actions/runs/49021663051/artifacts/16637630268) | [Footage](https://github.com/techrote/astromecha/actions/runs/49021663051/artifacts/16637630281) |
| smoke-firefox | [Reports](https://github.com/techrote/astromecha/actions/runs/49021663051/artifacts/16637191598) | [Footage](https://github.com/techrote/astromecha/actions/runs/49021663051/artifacts/16636684585) |

## Read-only instrumented specimen
[Draft PR #5](https://github.com/techrote/astromecha/pull/5); separate branch, not byte-identical. Source `6411963e37bcfe6dccbb51a844449921f3b35374`, tree `8b260d8ee3ff92d9039c06cd511304e2c122327b`, [export](https://github.com/techrote/astromecha/actions/runs/49022423688/artifacts/16637940328), SHA-256 `233823769c55801490988aff0a3fec9db858af167119138d6ddd827d3c191d11`. Export and both gameplay jobs succeeded. 3556 nominal 20 Hz samples total; no observer/browser drops, no automation/aim-override samples, no receipt gaps. Sampling median 100 us, p95 200 us, excluding serialization and bridge transfer. Aim: 1662 samples, 1062 same-collider, 241 limited, 346 no view hit, 13 different collider; 26 receipts/21 hits. Same-collider projected error p95 0.000061 px, numerical correspondence only, not hit accuracy. Camera: 1894 samples, all 114 fire-request samples limited, zero eligible and zero shots. Quaternion camera p95/peak aim 0/0 deg/s; camera run 0.000671/57.66 deg/s, hull peak 385.60 deg/s; engine-wall intervals, not atomic render timing. Camera recoil remains unqualified. 
| Scenario | Reports | Footage |
|---|---|---|
| aim | [Reports](https://github.com/techrote/astromecha/actions/runs/49022423688/artifacts/16638090272) | [Footage](https://github.com/techrote/astromecha/actions/runs/49022423688/artifacts/16637327371) |
| camera | [Reports](https://github.com/techrote/astromecha/actions/runs/49022423688/artifacts/16637531737) | [Footage](https://github.com/techrote/astromecha/actions/runs/49022423688/artifacts/16637173084) |

## Retained failures and limitations
- 49020319095: system FFmpeg absent; corrected runner provisioning.
- Local browser policy blocked ordinary navigation; no bypass or local gameplay claimed.
- 49022011122: uploaded export omitted manifest-listed dotfiles. Both gameplay jobs correctly stopped before browser; [aim report](https://github.com/techrote/astromecha/actions/runs/49022011122/artifacts/16637655602), [camera report](https://github.com/techrote/astromecha/actions/runs/49022011122/artifacts/16637426619). Corrected include-hidden-files; final run above passed.
- The pilot uses observation-guided propulsion/braking and bounded scripted cursor/hull adjustments; not a geometry-aware autonomous navigator/aim controller. No medical comfort limits, owner GPU equivalence, exact video timestamp sync, collision clearance, unique render FPS, exact shot-opportunity count or actual service billing claim.

## Reproduction
Use [operating documentation](gameplay-laboratory.md) and the machine-readable [continuation manifest](gameplay-lab-continuation.json). To schedule another campaign, explicitly edit campaign.json on research branch; no default-branch workflow availability assumption. Separate artifact retention: raw/converted footage 7 days, reports 30 days, instrumented export 14 days. Retrieve early. Preserve both tested source identities and failure evidence. Next mission: AIMING-AND-CAMERA-CHARACTERISATION-002, prioritize browser calibration, prediction/geometry-aware ordinary input, valid recoil and avoidance cases, calibrated common timeline and matched timing/performance controls.
