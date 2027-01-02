# Propulsion reconciliation and retained adverse evidence

## Throttle failure: measured cause

The final donor `D reduces setpoint` failure is retained as a failure. Its application source is `5301fcd6856866bf6803ff8c7e3e237ef520de6c`, tree `047461c5c480551b78d447e98331a6af3eec45e6`; the [original recording and observations](https://github.com/techrote/astromecha/actions/runs/49059383641/artifacts/16652749781) remain unchanged. The cumulative [read-only recovery job](https://github.com/techrote/astromecha/actions/runs/49066198627/job/150928980064) recovered the original archive using the authenticated Actions artifact API. A compact extracted receipt is in `donor-throttle-input-summary.json`.

The high-frequency observations establish that E and D worked with the documented physical-time semantics:

| Input | Admitted physical samples | Setpoint change | Expected change |
|---|---:|---:|---:|
| E | Ticks 289–338, 50 held ticks | 0.500000 → 0.816667 | +0.025 + 0.35 × 50/60 |
| D | Ticks 353–391, 39 held ticks | 0.816667 → 0.564167 | −0.025 − 0.35 × 39/60 |

The old pilot requested 30 global ticks for each hold. Browser dispatch, synchronous logging calls, low-frequency observation and physical admission were not the same clock, so these were not equal-duration physical holds. D was at 0.605000 on physical tick 384 and crossed below 0.60 on tick 385. The failed Boolean check was followed by a separate diagnostic-state read: that later stored state was tick 398 at 0.564167, which satisfies the unchanged `0.35 < setpoint < 0.60` predicate. This is direct evidence of asynchronous observation/check timing, not evidence of incorrect throttle reduction.

The cumulative controller keeps the same 0.025 fresh-press step and 0.35/s held rate. It now exposes admitted tap counts, direction, held physical ticks and held seconds. The ordinary browser pilot waits for the admitted hold and then a released axis before the original setpoint assertion. It additionally verifies the observed setpoint against the exact admitted tap/time arithmetic. Predicate and diagnostic state are captured in one synchronous browser read, so future failures cannot pair a stale Boolean with a newer state.

Authenticated native qualification on clean specialist source `975593d86b1619ae88c53fa2cc9fadda4d71e99d` passed 83/83 checks. Clean follow-up `3aa80134a70aa065d6e7c5d31d6239f464999b2e` passed 84/84, including explicit selection of the original isolated-hull comparison. These are specialist-source results; final cumulative source qualification remains separately required.

## Station-keeping: measured cause and corrective experiment

The [original station-keeping artifact](https://github.com/techrote/astromecha/actions/runs/49059383641/artifacts/16652749932) completed its ordinary inputs but failed its inward range-recovery predicate. Its original action plan is preserved at `../cumulative-flight-and-articulation-001/historical-esdf-stationkeeping.json`.

The old pilot released yaw after observing an 80° hull/target angle; finite angular momentum and actuator response carried it to 108.000°. The subsequent nominal tangential main burn therefore already had an outward radial component. After outward lateral trim the target range was 195.307 m and closing velocity was −2.219 m/s. The inward lateral burn delivered a real 2.425 m/s velocity change, but hull/target geometry drifted to 121.824° and the final closing velocity remained −0.483 m/s. Range increased to 204.849 m. The available finite lateral authority worked; the trajectory did not budget sufficient stopping impulse or control its initial transverse attitude.

The corrective pilot uses an explicit finite-yaw stopping lead, then ordinary small yaw corrections until the measured attitude is within five degrees of transverse. It performs a tangential main burn and deliberate outward trim, applies inward lateral thrust until both radial reversal and actual range recovery are measured, then uses the opposite lateral thrust to control subsequent inward approach. The pilot derives a finite physical-time budget from observed geometry, radial velocity, tangential speed and the existing industrial lateral authority. Failure to meet that budget remains a failure. No thruster force, reverse propulsion, braking shortcut, pose or velocity setter was added.

Original range-increase, range-recovery and tangential-momentum predicates remain. Added predicates require actual radial reversal, the tighter initial transverse attitude and a controlled final radial velocity. This is a new, recorded corrective experiment; it does not recategorize the old failed trajectory as a pass.

### Cumulative corrective browser result

Source `cc54262181d563df19379a0f3b75a3ba65243166`, tree `9dd7858c58123fb112e94ba03d1be6cc9818e46c`, passed all seven ESDF browser scenarios in [Web run 49066198627](https://github.com/techrote/astromecha/actions/runs/49066198627). `propulsion-browser-cc5426.json` records every job, artifact ID and archive digest. This is ESDF subsystem qualification; it is not complete cumulative publication admission.

The [modes recording and telemetry](https://github.com/techrote/astromecha/actions/runs/49066198627/artifacts/16655204748) completed the unchanged original throttle predicates and both additional admitted tap/time checks. The [station-keeping recording and telemetry](https://github.com/techrote/astromecha/actions/runs/49066198627/artifacts/16656053272) passed all nine analyzed predicates. Measured transverse attitude was 94.346°. Range progressed from 184.966 m after tangential travel to 189.447 m after outward trim, then 187.598 m after inward thrust. Closing speed changed from −1.343 to +1.506 m/s while tangential speed remained 3.837 m/s. The subsequent opposite lateral burn also passed the required absolute radial-speed bound of 0.30 m/s. Maximum commanded axial RCS residual was 0.000168 N.

The [combined ESDF recording and telemetry](https://github.com/techrote/astromecha/actions/runs/49066198627/artifacts/16656078926) completed all nine analyzed predicates and detached three real material cells. Actual scenario wall time was 89.928 s, with 5,309 recorded physical samples totaling 88.483 simulation seconds. The retrograde turn took 7.483 s and 37.480 m; the deliberate burn including spool tail took 5.617 s and 10.774 m, reducing measured arm-equipped hull speed from 4.911 to 0.275 m/s. Hull motion includes physical internal machinery reactions; it is distinct from complete-assembly momentum. The archive is 143,727,763 bytes, so workflow time spent retaining observation data must not be mistaken for gameplay simulation time.

## Mechanical authority and console integration

With a real active grip, ESDF suspends passive translational and angular assistance and retained automatic alignment. Explicit finite lateral, vertical and attitude inputs remain available. Main engagement is visibly inhibited; an already-engaged engine is cut when grip is established and its existing physical spool decays normally. Release never re-engages it: the pilot must deliberately press Shift again. No contact impulse is removed or overwritten.

The initial cumulative preflight also exposed a distinct console integration failure: the combined scenario could not scroll to `SELECT TARGET UNDER AIM`. The old scroll location was the content centre, where sliders or dropdowns can consume wheel input. The corrected pilot uses the actual observed vertical scrollbar and records every scroll attempt. A second definite merged-tooling bug sent every action button through the arm-course reset path; selecting a target intentionally keeps the menu open, so only actual `arm_laboratory` buttons now wait for a reset. Neither correction changes the owner-facing action semantics or bypasses the ordinary console.

The isolated-hull historical ESDF suite explicitly chooses the owner-accessible arm-free field comparison and preserves its original coast tolerances. The cumulative native suite separately tests the ordinary articulated loadout and complete-assembly momentum. Internal hull/arm momentum redistribution is not treated as hidden external damping, nor used to weaken the original isolated-hull predicates.

## Adversarial follow-up: persisted startup policy

A real default-launch probe found an initialization inconsistency that forced-preset qualification did not exercise. After saved Assisted settings, the next ordinary application called its mode `acro` while its actual submitted command still enabled translation assistance. After saved Manual settings, it called its mode `acro` while angular-rate assistance remained disabled. The explicit `--esdf-controls` launch flag already reset those flags, so the existing ESDF campaign could not detect the ordinary repeat-launch case.

The bounded correction initializes the two mode-derived flags together with the advertised initial Acro mode. It changes no physical force, inertia, spool response or active-flight mode switching. Clean specialist source `1c6bb150ac2fce05c4a05381f4921e5e4d21e2a2`, tree `4876b25f12180cbdae6012b985b9ec17cf4fbcbc`, passed the new actual-Rapier default-launch suite: 14/14 checks across persisted Assisted, Manual and Precision settings. Every restart submitted inertial translation, angular-rate assistance and an unengaged main engine. The suite deliberately accepts no preset override and restores the original persisted settings after testing. Final cumulative native qualification must include this suite on both platforms.

The source audit also followed ordinary pause, pointer capture, focus loss, preset switching, Shift-repeat admission, main cutoffs, active-grip authority, release and RCS allocation. ESDF remains limited to finite lateral/vertical translation and finite attitude commands; its axial RCS allocation is balanced and its legacy B path is inactive. Main inhibition does not reset physical spool or momentum and has no automatic re-engagement path. Arm input arming is reviewed separately by the articulation specialist, with deliberate release retained as an explicit operator action.
