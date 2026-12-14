# ESDF propulsion and inertial controls — owner evaluation and locomotion handoff

**Disposition:** Experimental / Draft / HOLD; PR #10. Never promote an unqualified build. The selected integrated evaluator is unchanged.

## Exact identity and evidence

Owner foundation: `2b698b85bc4d63eb1a9f31c830ed7fe1a656a4b5`, tree `2c3c46ae9bf0a44eb023144e88c755d208529244`. Application candidate: `21ea4d710a0fcd01052eeef345c4610a5e51094d`, tree `36788361f97af4783abe09e345d220303db83e11`. This documentation is a subsequent documentation-only checkpoint, not a new application claim.

First physical trial `89c06a8f53315085910704714b155859d9f02bed`, tree `db914b46d57f287ee23400a52c69c66cd7f32afd`: new ESDF native suite **74/74 passed on Linux and Windows**, authenticated Rapier3D 0.36.1 / Godot 4.7.2. Full native qualification failed on both platforms: typed-array mode cycle and the retained manual F-alignment trial overwriting the legacy preset with the new ESDF defaults. Do not reinterpret the adverse record as a pass. The first Web export completed successfully, but browser admission is distinct.

- [Original native campaign](https://github.com/techrote/astromecha/actions/runs/49058396359); [Linux adverse evidence](https://github.com/techrote/astromecha/actions/runs/49058396359/artifacts/16652647988); [Windows adverse evidence](https://github.com/techrote/astromecha/actions/runs/49058396359/artifacts/16653030527)
- [Original Web campaign](https://github.com/techrote/astromecha/actions/runs/49058396369); [export, NOT qualified](https://github.com/techrote/astromecha/actions/runs/49058396369/artifacts/16652672825)
- Corrective application `070bdc904ea320bae6bcc80c9e2ea959fbd707db`, tree `b0bcab5d798a69a245a2d4385aece643160a4b99`: corrected typed mode cycle and made historical test preset explicit without relaxing its physical assertions. Fixed browser low-speed X trial ordering and observation archive decoding. [Native](https://github.com/techrote/astromecha/actions/runs/49058657682), [Web](https://github.com/techrote/astromecha/actions/runs/49058657607).
- Current application adds real selected-asteroid station-keeping trial, ordinary console button observation, target-relative range and velocity metrics. [Current native](https://github.com/techrote/astromecha/actions/runs/49058836873), [current Web](https://github.com/techrote/astromecha/actions/runs/49058836949). At writing, full current-source qualification and video review are pending.

## Operator quick reference

| Input | ESDF action |
|---|---|
| Shift | Toggle main engine; no change on key repeat; retained setpoint |
| E / D | Raise / lower setpoint, 2.5 percentage points per fresh press plus 35 points/s while held |
| S / F | Left / right lateral RCS |
| Space / Z | Up / down RCS (native Ctrl also descends; browser Ctrl opt-in only) |
| A / G | Yaw left / right |
| W / R | Roll left / right; camera roll instead while RMB held |
| C / V | Nose down / up |
| Q | Explicit aim alignment, selectable hold or toggle |
| Hold X | Request retrograde attitude through finite RCS |
| T | Toggle full hull-attitude camera lock |
| Mouse / LMB | Independent aiming / fire |
| RMB + mouse | Independent spherical camera orbit |
| Wheel | Camera rest distance |
| Tab | Cycle Manual / Assisted / Precision / Acro |
| M or Esc | Flight console; pauses/disengages retained propulsion |
| H / J / P | Help / diagnostics / capture (F1 / F3 / F9 alternatives) |
| Backspace | Centre aim |

Fresh install defaults to ESDF, Acro, hull-relative attitude and lateral/vertical translation. Configurable frames, alignment activation, assistance and legacy preset are in the console. The legacy layout retains its historical W/Shift, F alignment, G tool and B braking behaviour. For isolated comparisons use Web query `?controls=legacy` or `?controls=esdf` (combine other query options with ampersands), native user argument `-- --legacy-controls` or `-- --esdf-controls`. Browser Z avoids Ctrl+W/R reserved shortcuts; actual physical Alice keyboard comfort remains an owner evaluation matter. The Shift binding is generic Shift, not restricted to left Shift. Full arbitrary key-remapping and ESDF controller mapping were not undertaken; console preset and frame choices are the initial remapping surface. Number row, B and other unassigned inputs remain available for future equipment/locomotion in ESDF.

## Propulsion and safety model

Requested setpoint, engagement, effective command, physically delivered thrust and spool are separately observable. Shift toggles engagement, E/D work in standby, and release of Shift does not cut a deliberate ordinary burn. Pause, focus loss, capture release, profile reset/recovery and preset changes disengage engine; a fresh deliberate engagement is required. Force decays through the existing physical spool; cutoff is not a teleport or instantaneous velocity change. Requested setpoint starts at 50% and is retained when disengaging within a craft session.

Retrograde procedure: disengage, hold X, wait READY, Shift to burn, disengage, release X. X itself never engages thrust. Entry speed >0.5 m/s; READY at error <=12 degrees and total angular rate <=0.18 rad/s. Explicit physical angular-rate override even in Manual. Deterministic hull-local yaw fallback for the antipode. Engagement is cut if alignment error exceeds 18 degrees, spin exceeds 0.3 rad/s, X released, or manual hull attitude intervenes. Low-speed cutoff uses nominal residual main-engine spool impulse plus a 0.12 m/s margin, floor 0.18 m/s; request is blocked until X released. No automatic resume after inhibition. World-space velocity is the retrograde reference. Target-relative translation assistance is retained separately, but **target-relative X alignment is not implemented**. Target relative motion is observable for follow-up.

No dedicated axial RCS command, no B universal braking and no longitudinal assistance in ESDF. Existing real nozzles remain. The 18-sweep bounded wrench allocator is followed by a projection balancing positive/negative longitudinal RCS force targets; delivered force may have transient residuals due to physical spool/health. No instantaneous physical state assignment. Lateral/vertical assistance acts in hull axes and may incidentally oppose world travel when orientation changes: this is real limited RCS, not hidden arbitrary reverse authority. Camera-frame translation is projected onto the available hull lateral/vertical plane. Acro requests angular rates, finite rate arrest on release and no translation damping by default; Raw Manual retains angular momentum; Assisted and Precision have lateral/vertical damping and rate control. Independent assistance toggles preserved.

## Measured first trial and refinement

Linux authenticated native ordinary-input industrial trial, original source only:
- Coast after engine spool decay: measured velocity change (0,0,0) over 90 physics ticks.
- Turn from opposite attitude: 8.083333 s, 33.85638 m travel, 4.188416 m/s, alignment error 0.057123 rad (3.273 degrees).
- Deliberate retrograde burn including spool tail: 4.300 s, 6.14899 m displacement, residual 0.100812 m/s, low-speed cutoff; total turn plus burn displacement magnitude sum 40.005 m (not a measured path length).
- Healthy combined lateral/vertical and pitch/yaw/roll tests command nearly zero net axial RCS (<0.001 N in the listed cases) with finite delivered torque. Industrial roll saturation delivered 15370.86 Nm vs requested 15840 Nm. Damage case retained axial target balance.
- This establishes a practical lesson: at 4.19 m/s, reorientation consumed far more distance than the burn. The subsequent HUD refinement uses a finite angular acceleration/rate trapezoid or triangle slew estimate instead of presenting a simple angular rate floor as the expected turn distance. It remains advisory, not a stopping guarantee, and does not model existing angular momentum, saturation, damage or external contact. No gameplay-derived retuning of torque or cutoff is claimed beyond this evidence-driven advisory refinement.

## Locomotion integration contract

| Loadout | Mass | Main force / acceleration | Lateral acceleration | Vertical acceleration | Main spool up/down |
|---|---:|---:|---:|---:|---:|
| Industrial | 14,000 kg | 56,000 N / 4.0 m/s² | 0.40 m/s² | 0.30 m/s² | 0.42 / 0.18 s |
| Balanced | 10,000 kg | 65,000 N / 6.5 m/s² | 0.80 m/s² | 0.65 m/s² | 0.30 / 0.14 s |
| Survey | 6,500 kg | 52,000 N / 8.0 m/s² | 1.50 m/s² | 1.30 m/s² | 0.20 / 0.10 s |

Nominal healthy single-axis authority; real output subject to concurrent torque demands, spool and damage. Responsive rotation angular acceleration ceilings in pitch/yaw/roll: industrial 0.22/0.275/0.22 rad/s²; balanced 0.3575/0.4125/0.33; survey 0.605/0.66/0.55. Responsive rate ceilings industrial 0.50/0.45/0.525 rad/s, balanced and survey 0.65/0.65/0.65. Actual combined allocation is measured rather than presumed; Precision reduces authority. Remaining residual axial speed is intentionally managed by small retrograde burns, reorienting and using physical lateral/vertical RCS, or future contact/grip constraints. No omnidirectional fine braking.

Future articulated programme should consume the fixed 60 Hz Rapier rigid-body authority, explicit finite force/torque admission, generation/sequence fencing, real body-local and world-space transforms, mounted aim and selected-target relative velocities. Contact/grip actuators should own their own bounded force/joint/contact commands and constraint receipts, cooperate with flight command inhibition, expose tension/normal/slip state, and avoid velocity or pose assignment. Do not repurpose the reserved number row or existing flight inputs without explicit design approval. Candidate integration surfaces: flight command receipt and generation, hull attitude/position, real tool target/hit, reference body and target-relative velocity. Arm reach, grip selection, contact controller, articulation and grapple locomotion are **not implemented here**.

## Admission/continuation

Review the exact current source jobs (not just green donor tests). Require native suites and portable package, authenticated Web export, historical browser regression and all ESDF ordinary-input trials, retained footage and high-rate samples. ESDF trial matrix: compatibility Chromium Standard and Firefox Laboratory; Firefox low/medium retrograde, control modes, combined, and asteroid-relative station-keeping. Inspect actual acquisition, coast, burn, inhibition, camera and target separation, and any evidence gaps. Existing Standard/Fast/Laboratory/Laboratory-batched profiles remain. If the current source passes, produce separate content-addressed preview, verify correct served identity and do not change selected public evaluator. If a job fails, retain its evidence, correct the specific cause and requalify exact source. A completed export alone is not qualified publication.

Owner keyboard ergonomics, subjective feel and close-range station-keeping/drive-by efficacy remain unaccepted; pending browser observations must not be presented as measured facts. No mainline merge, no articulated programme launch.

## Subsequent exact evidence checkpoint

Application `21ea4d710a0fcd01052eeef345c4610a5e51094d` / `36788361f97af4783abe09e345d220303db83e11` now passed full native qualification on Linux and Windows, including source-matched portable delivery: [Linux](https://github.com/techrote/astromecha/actions/runs/49058836873/artifacts/16652494478), [Windows](https://github.com/techrote/astromecha/actions/runs/49058836873/artifacts/16653066867). [Exact Web export](https://github.com/techrote/astromecha/actions/runs/49058836949/artifacts/16652986631) succeeded; the ordinary historical browser jobs passed both engines.

Actual ESDF mode comparison [recording and data](https://github.com/techrote/astromecha/actions/runs/49058836949/artifacts/16652064636) PASS: Manual angular speed 0.888355 to 0.890249 rad/s over 1.717 s; Acro 0.692928 to 0.000277 rad/s over 3.417 s. 1,449 samples; maximum commanded axial RCS residual 0.000244 N, delivered transient maximum 197.494 N; 20.333 simulated seconds / 20.513 draw-wall seconds, 31.30 engine draws/s on software Firefox Laboratory (not displayed FPS).

[Firefox compatibility](https://github.com/techrote/astromecha/actions/runs/49058836949/artifacts/16653031509) and [Chromium compatibility](https://github.com/techrote/astromecha/actions/runs/49058836949/artifacts/16653260867) both SCRIPT_COMPLETE, all 8 ordinary input assertions and propulsion analysis PASS. Initial strict render measurement FAIL because 48 and 42 paused draws respectively violate the throughput benchmark's no-pause requirement. Independent reanalysis of both actual archives with mixed-clock predicates passed: ordered fixed-step physics, no observer/render drops, unchanged projection and generation. Firefox 904 active physical samples (15.067 s) / 17.352 wall s; Chromium 1997 samples (33.283 s) / 38.672 wall s. The original strict benchmark is retained; tooling-only successor `5301fcd6856866bf6803ff8c7e3e237ef520de6c` / `047461c5c480551b78d447e98331a6af3eec45e6` adds a separate mixed gameplay measurement and actual recorded video metadata gate. [Native rerun](https://github.com/techrote/astromecha/actions/runs/49059383621), [Web rerun](https://github.com/techrote/astromecha/actions/runs/49059383641). These are not yet claimed complete.

The original Firefox medium-speed [archive/52.12-second recording](https://github.com/techrote/astromecha/actions/runs/49058396369/artifacts/16651894891) completed all input assertions; archived metrics were red solely because the initial parser missed the payload wrapper. Direct inspection confirms 1,748 samples and max commanded/actual axial RCS residuals 0.000183/25.199 N. Coast delta 0.00558 m/s over 2.35 s. Actual retrograde turn 6.317 s/39.707 m, ready angle 2.940 degrees, then burn/tail 6.10 s/15.054 m, 6.286 to 0.099636 m/s. Peak burn angle 0.625 degrees. The [combined archive/160.8-second recording](https://github.com/techrote/astromecha/actions/runs/49058396369/artifacts/16652529013) likewise completed all ordinary checks, actual excavation and propulsion checks; 4,919 samples and 81.529 scenario wall seconds. Range 118.095 -> 114.201 -> 111.796 m at hull/target angles 102.85 -> 103.17 -> 103.44 degrees, demonstrating transverse motion but not yet close-contact station keeping. Three detached cells, 0.104266 m/s post-burn residual. The newer dedicated transverse drive-by experiment is separate. Initial Chromium failed the X blocked assertion after release; the successor corrects the ordering and confirms both browsers. Preserve historical adverse evidence and do not treat independent reanalysis as a green GitHub workflow.

**HOLD remains:** exact final-source campaigns are pending; no qualified hosted experimental preview has been published, no public selection changed. Full arbitrary remapping, target-relative X, physical Alice keyboard ergonomics, close-range contact/arm system and owner acceptance remain outside completed evidence. No gratuitous retuning of a demonstrably stable physical braking controller was performed; evidence-driven changes correct the real mode-selection fault, explicit held-key timing and finite slew advisory, and retain measured physical behavior.
