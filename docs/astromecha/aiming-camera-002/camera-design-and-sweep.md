# Camera geometry and analytical tether comparison — Mission 002

This report characterises the camera mathematical kernel and synthetic presentation geometry. It does **not** establish actual browser gameplay, owner comfort or Rapier movement qualification. Those are separate campaign results. The first camera implementation is commit `fff0021`; the accompanying geometry receipt records hashes of the exact tested files.

## Independent angular frame

The camera stores one normalized quaternion. Mouse orbit applies yaw and pitch increments about its own current axes; RMB plus Q/E applies local camera roll. There is no world-up reconstruction, Euler accumulator, pole clamp, automatic inversion or release spring-back. Position following never calls `look_at`: moving the follow centre cannot rotate the optical axis.

R requests full hull attitude lock. Acquisition slews at at most 1.5 rad/s towards the current interpolated hull quaternion. Once that relationship is acquired, the camera copies the complete interpolated physical orientation, including roll. Its nominal position is directly astern with zero lateral offset. Unlocked free view retains the current quaternion. A deliberate RMB orbit visibly disengages lock. The free-view 3 m screen-up framing offset transitions to zero at 6 m/s while acquiring; releasing lock restores that framing offset without changing the selected angle.

The actual geometry determines the HUD state. A camera stopped off-axis by a swept obstruction is not labelled an exact hull lock. An axial shortening remains a valid locked relationship. Acquisition while an already rapidly tumbling hull outruns the 1.5 rad/s acquisition slew can take longer or remain acquiring; this is a deliberate finite acquisition limit. Once acquired, severe hull tumbling is fully reflected in the view. The user can press R or begin RMB orbit to leave it.

## Follow models

| Setting | Positional response | Angular response |
| --- | --- | --- |
| `rigid` | Nominal distance with obstruction shortening and release recovery | Independent quaternion or exact hull attitude, according to R |
| `radial` | Spring displacement only along the selected camera axis | Identical to rigid |
| `elastic_3d` | World-space spring displacement of the follow centre | Identical to rigid |

Every elastic setting uses the axial model while hull lock is requested. The selected and effective models are both reported. This preserves directly astern geometry instead of quietly turning the camera towards an offset craft.

The kernel solves `e'' + 2 ζω e' + ω² e = -a_target` analytically for each step, with distinct underdamped, critical and overdamped solutions. The state is displacement from the nominal centre and **relative** velocity, not a world-velocity drag. Target acceleration is estimated from consecutive physical velocity observations. Consequently the steady coasting equilibrium has no speed-dependent lag. The analytical comparison also records the contrasting world-damped equilibrium: at 8 m/s, ω=3.5 and ζ=1, that alternative would retain 4.571 m of lag even at constant speed. That alternative is not implemented in the evaluator.

Rendered velocity changes are sampled, so an exact mathematical transition does not make the entire real-time camera immune to physics/render sampling differences. Large frame intervals above 0.25 s reset the relative spring; reset counts are observable. The displacement and relative spring velocity are bounded. Settings changes and explicit reset clear stale spring state.

## Parameter sweep

The independent SciPy matrix-exponential reference evaluated 81 combinations: three follow models, nine parameter pairs and three prescribed profiles. The profiles cover heavy-craft main acceleration, coasting and braking; combined lateral/vertical movement; and repeated short main impulses. The principal profile contains 2 s at 4 m/s², 4 s coasting, 8 s braking at 1 m/s², then 6 s settling. It omits the game's real actuator spool and assistance so the prescribed signal remains interpretable.

For radial following under that main/coast/brake profile:

| ω (rad/s) | ζ | Peak extension (m) | Coasting settle to 5% or 1 cm (s) | Rebound after coasting starts (m) |
| --- | --- | --- | --- | --- |
| 2 | 0.7 | 1.0418 | 1.47 | 0.0479 |
| 2 | 1.0 | 0.9111 | 2.42 | 0 |
| 2 | 1.3 | 0.8082 | 3.52 | 0 |
| 3.5 | 0.7 | 0.3415 | 0.83 | 0.0151 |
| 3.5 | 1.0 | 0.3241 | 1.37 | 0 |
| 3.5 | 1.3 | 0.3109 | 1.98 | 0 |
| 6 | 0.7 | 0.1162 | 0.45 | 0.0051 |
| 6 | 1.0 | 0.1111 | 0.68 | 0 |
| 6 | 1.3 | 0.1106 | 0.95 | 0 |

Initial owner comparison: **radial, ω=2 rad/s, ζ=1, 3 m maximum displacement, 24 m rest distance**. It produces more visible acceleration response than ω=3.5 without the rebound of ζ=0.7. The subtler conservative alternative is radial ω=3.5, ζ=1. The rigid mode remains the launch default until recorded gameplay and owner evaluation justify selecting an elastic default. Three-dimensional following remains an experiment because lateral framing adds another variable without strengthening the axial acceleration cue.

The 30/60/120 Hz and irregular 7–113 ms analytical integrations split steps exactly at prescribed acceleration transitions. Their final-state differences were below `2.65e-17` in double precision. This checks the mathematical comparison, not achieved browser cadence.

![Analytical camera sweep](camera-analytical-sweep.png)

## GDScript and geometry checks

Godot 4.7.2 completed 35 checks in the initial isolated fixture and 37 after adding conservative visual-envelope framing. Three vertical revolutions travelled 18.84955697 rad, traversed both former poles and returned to the initial quaternion. The largest intended 1.5° incremental step was 0.02618006 rad. Camera roll matched 0.9 rad/s without changing the fixture hull. Acquisition remained bounded by 0.02500010 rad per 60 Hz step. With prescribed multi-axis tumbling after lock, the maximum quaternion discrepancy from the interpolated hull was `2.83e-7` rad and lateral departure from the exact astern axis was `7.58e-6` m.

All nine GDScript spring parameter pairs matched their single-step analytic transitions across 30/60/120 Hz and irregular intervals within `6.63e-6` aggregate displacement/velocity error, including float-vector rounding. Each settled towards zero relative offset during steady coasting. A sphere-clearance obstruction fixture confirmed shortening and a bounded release increment below 0.7 m per 60 Hz frame. A large-frame interval reset remained finite.

The fixture uses prescribed body poses to inspect geometric relationships. It does not inject these controls into the application or expose them to the gameplay laboratory. The initial collision fixture used the built-in backend. A subsequent identical fixture plus an explicit backend assertion completed **38/38 checks on RapierPhysicsServer3D 0.36.1**. Sphere clearance shortened the 24 m arm to 10.4811 m actual separation without final overlap; release recovery advanced by 0.6047 m on its first 60 Hz step. Both fixtures remain separate from the required ordinary-input Rapier browser campaign. The Rapier receipt records the exact script adaptation and native binary hashes.

## Collision and remaining measurement boundaries

Camera clearance uses a 0.55 m sphere, first swept from the spacecraft centre towards the proposed elastic position, then along the actual previous-to-next camera path. The final endpoint is explicitly checked because motion sweeps ignore an already intersecting starting shape. Obstruction discards stored spring energy and arm recovery is limited. An endpoint overlap falls back to the previous safe position, or a bounded same-arm search at initialisation/reset. Successful correction is reported as `endpoint_recovered`; unresolved final overlap is reported as `clearance_failed`.

Read-only observations expose selected/effective model, target and actual orientation, interpolated hull-relative quaternion, actual and nominal positions, spring-only and total relative velocity, rest distance, separation, obstruction and path flags, projected craft centre, and reset count. Model bounds are a cached envelope of the actual mesh AABBs plus conservative full tool articulation and recoil reach, projected through the current camera. They exclude exhaust and are explicitly approximate, not a measured visual silhouette. Eight projected corners provide viewport coverage and near-plane-clearance proxies. The input-requested orbital quaternion and actual Camera3D quaternion are distinct observations until a camera update; camera-state process-frame and engine-time stamps expose the update age. Optical-flow and actual footage are needed to assess apparent size, framing readability, abrupt visual events and interaction with the tool reticle.

Run the independent sweep with `python tools/astromecha/gameplay_lab/camera_sweep.py --output <directory>`. The compact JSON/CSV results, plot and geometry receipt accompany this document.

## Acquiring lock from three-dimensional elasticity

A subsequent prescribed Rapier probe found a real presentation discontinuity: engaging R switched the effective follow model from 3D to axial and cleared existing spring displacement immediately. With 2 m/s² lateral acceleration for 2 s, ω=2 and ζ=1, the camera had 0.454211 m of lateral lag. Lock engagement moved the camera by 0.465089 m in one 60 Hz step, including the otherwise expected 0.1 m vertical framing transition. Its angle did not change; the problem was positional.

The correction preserves the axial spring and carries the lateral position and relative velocity through a separate 0.5 s quintic acquisition transition. That transition ends at zero lateral position, velocity and acceleration. It is explicitly a presentation transition, not a redefinition of spring physics. The exact-lock label waits for it to finish. Mid-acquisition unlock restores the remaining lateral state to the 3D spring, and obstruction/reset clears stored transition energy.

The same actual-Rapier fixture then measured a 0.100005 m first total step and 0.001053 m first lateral step. The maximum lateral step across acquisition was 0.028866 m; mid-acquisition unlock moved laterally by 0.025732 m. Final axial lock remained exact. All twelve new regression checks passed, including a real sphere-query obstruction clearing acquisition energy. Earlier uncorrected evidence remains in `camera-lock-transition.json`; the ordinary-input before/after browser campaign is recorded separately and must be consulted before making a visual or comfort claim.
