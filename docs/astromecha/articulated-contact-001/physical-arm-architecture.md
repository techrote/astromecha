# Physical arm architecture and bounded evidence

The experimental manipulator contains three real rigid bodies and three native constrained joints. The 650 kg upper beam and 450 kg forearm are each 2.5 m long; the 100 kg contact pad is 0.64 m deep. The total 1,200 kg is reserved from the configured mecha mass before assembly creation. It is not added on top of the nominal loadout. These values and all torque, speed and travel limits are authored in `gameplay/astromecha/arms/mechanical_config.gd`.

## Physical authority

Every rendered beam is a child of the corresponding `RigidBody3D`, and its box collision geometry matches its rendered box. Arm bodies are children of an inertial scene service, not a moving hull transform. Creation assigns the current hull rigid motion to the newly allocated masses. Ordinary actuation, contact, grip and release never write link or hull transforms or velocities.

The shoulder, elbow and wrist use `Generic6DOFJoint3D` with all translations locked. Angular limits are real solver constraints around the assembly's initial joint frames. The shoulder limits are ±(1.70, 1.40, 0.65) radians; the elbow permits ±1.35 radians around its X axis while Y/Z are locked; the wrist limits are ±(1.50, 0.50, 0.50) radians. They are structural stops, not motor targets. No native joint motor or spring is enabled. A separate forward reach cone of 78° and 2.05–5.42 m target range restrict player intent.

Three finite torque servos drive these joints. Maximum torque is 9,000 Nm at the shoulder, 6,500 Nm at the elbow and 380 Nm at the wrist. Controller reference speed is bounded at 0.85 rad/s. Each applied torque is paired with its equal and opposite parent torque. The target is an inverse-kinematic reference; only these torques and native constraint reactions move the physical assembly. Internal torque pairs introduce no analytical net linear or angular impulse.

The torque solve uses the measured parent/child world inverse inertia and a backward-Euler response for damping and stiffness. This matters because a long beam's axial inertia is much smaller than its transverse inertia. An initial isotropic explicit damper caused sustained low-inertia twist oscillation despite small positional joint errors. The corrected implementation removes that oscillation without changing the torque caps, assigning velocity, or weakening tests.

Actuator work and absorbed work are sampled from delivered torque times the mean measured relative angular velocity across each solver step. This includes startup acceleration. These are numerical work estimates, not a claim of exact continuous-time energy accounting. Active motors can add energy; damping and inelastic contact dissipate it. Structural native constraints are ideal and unbreakable in this first arm version. Grip strength and failure are finite in the separate grip subsystem. Structural arm fracture is future work.

## Pinned backend audit

The authored mechanism targets authenticated Godot 4.7.2 and Rapier3D 0.36.1. The upstream wrapper source at [`7bd25b62de20078419f059e6a157df5ded350902`](https://github.com/appsinacup/godot-rapier-physics/tree/7bd25b62de20078419f059e6a157df5ded350902) was inspected directly:

| API | Pinned implementation and use |
|---|---|
| `PinJoint3D` | Real spherical positional constraint, but its Godot bias, damping and impulse-clamp settings are only stored. They do not tune the native spherical solver. The initial prototype used native pins plus explicit compliant torque servos; no ignored pin setting is used in the retained implementation. |
| `Generic6DOFJoint3D` | Native linear/angular limits and motor/spring fields are implemented. Angular signs are inverted by the wrapper to match Godot conventions. The retained symmetric limits avoid relying on an assumed sign; explicit disabled-motor stop experiments verify both directions. |
| `ConeTwistJoint3D` | Swing and twist map to native coupled angular limits; bias/softness/relaxation do not feed the native limit solve. It was inspected but not selected. |
| `HingeJoint3D` | Native velocity and position motors are implemented; Godot motor maximum impulse is converted using the physics timestep. It was inspected but the retained explicit torque solve gives shared native/Web telemetry and a uniform finite-authority contract. |
| `joint_set_solver_priority` | No-op in this pinned wrapper. It is not used for stability. |
| `body_set_extra_param(..., BODY_PARAM_ADDITIONAL_SOLVER_ITERATIONS, 4)` | Supported native per-body API. Four extra iterations are assigned to the three arm bodies and their connected physical island; global scene solver settings are unchanged. |

Relevant primary files are [`rapier_spherical_joint_3d.rs`](https://github.com/appsinacup/godot-rapier-physics/blob/7bd25b62de20078419f059e6a157df5ded350902/src/joints/rapier_spherical_joint_3d.rs), [`rapier_generic_6dof_joint_3d.rs`](https://github.com/appsinacup/godot-rapier-physics/blob/7bd25b62de20078419f059e6a157df5ded350902/src/joints/rapier_generic_6dof_joint_3d.rs), [`rapier_revolute_joint.rs`](https://github.com/appsinacup/godot-rapier-physics/blob/7bd25b62de20078419f059e6a157df5ded350902/src/joints/rapier_revolute_joint.rs), [`rapier_cone_twist_joint_3d.rs`](https://github.com/appsinacup/godot-rapier-physics/blob/7bd25b62de20078419f059e6a157df5ded350902/src/joints/rapier_cone_twist_joint_3d.rs), [`rapier_body.rs`](https://github.com/appsinacup/godot-rapier-physics/blob/7bd25b62de20078419f059e6a157df5ded350902/src/bodies/rapier_body.rs), and [`rapier_physics_server_impl.rs`](https://github.com/appsinacup/godot-rapier-physics/blob/7bd25b62de20078419f059e6a157df5ded350902/src/servers/rapier_physics_server_impl.rs).

These source findings establish API support, not native/Web equivalence by themselves. Browser qualification must execute the actual exported GDExtension runtime. No built-in Godot physics fallback is accepted.

## Mass, inertia and collision contract

`configure(hull, options)` runs after insertion of the service and the already mass-reserved hull. The default left shoulder is at hull-local (−3.05, 0.95, 0.05) m. Link COMs and initial frames come from the authored two-link solve and are available through `authored_initial_mass_properties()`.

The residual hull uses its authored mass and inertia. Moving links change assembly COM, inertia, angular response and propulsion response. `assembly_snapshot()` measures the actual assembly COM, all three columns of the full world inertia tensor about that COM, linear momentum, angular momentum about the world origin, kinetic energy, and every body transform/velocity. Off-diagonal inertia and all parallel-axis terms are retained. The assembled inertia is not falsely reported as identical to the original arm-free placeholder.

Each link uses the ship collision layer (1) and environment mask (2). Links retain asteroid/fragment collisions. Sibling-link and parent-hull pairs also have explicit collision exceptions. The shared arm layer/mask already filters arm-to-arm collisions, including a second arm; it does not resolve crossing machinery. The bounded two-arm laboratory trajectory verifies positive physical-box clearance throughout its parallel motion. Broad sideways sweeps, crossing targets and opposing-mech arm collisions require a later collision-policy qualification. Invalid hull removal retires the arm's constraints and physical bodies. Reset destroys the complete service before logical IDs are reused.

## Interface

| Member | Meaning |
|---|---|
| `configure(hull, options)` | Create the physical assembly once; fails if Rapier is not the actual backend. Options include arm identity, side and only bounded decreases of selected scalar actuator parameters. |
| `set_target_world(point)` | Admit a world-space reach intent, then preserve it as a hull-local actuator reference. Returns accepted/clamped/envelope reason; never moves a body. |
| `set_extension_input(-1…1)` | Change commanded reach at up to 0.65 m/s; while gripped the resulting joint forces move the hull and target. |
| `stow()` | Move the actuator target to its authored rest reach; does not release an active grip. |
| `set_enabled(bool)` | Enable/disable active torque servos. Native structural constraints remain present. |
| `set_gripped(bool)` | Expose grip state without resetting body motion or erasing stored compliance. |
| `end_effector`, `pad_local`, `outward_local` | Physical grip endpoint, local contact point (0,0,−0.32) m and local outward direction −Z. |
| `shoulder_world()`, `pad_world()`, `reach_limit_m()` | Actual positions and authored acquisition reach bound. |
| `get_bodies()` | The actual upper, forearm and pad bodies for collision filtering and closed-system accounting. |
| `snapshot()` | State, contact identities and native contact impulses, controller requests/deliveries, saturation, work, mechanical frames/limits, structural error and timing. |
| `assembly_snapshot()` | Full physical assembly state and mass/momentum/inertia evidence. |
| `retire(reason)` | Idempotent retirement; no release velocity is assigned. |

The future external art contract attaches visual components to these physical link frames. A Blender asset may replace meshes, but it must not own physical poses or silently change colliders, mass, COM or strength. Other mech designs can author different link geometry and mass in a later versioned configuration.

## Native numerical experiments and adverse evidence

`tests/astromecha/arm_articulation_test.gd` exercises free articulation, unassisted face contact at 0.25/0.5/1/2 m/s, and disabled-motor loaded elbow stops in both directions. The test writes full sample trajectories, body identities/transforms, mass/inertia, force/torque requests, contact impulses, momentum and work to the supplied `--report` path. A compact console result authenticates the backend for repository qualification.

Two evidence-driven corrections are retained in the mission evidence bundle:

- Initial explicit damping produced large axial chatter and 106.6 kg m²/s angular residual. The effective-inertia implicit torque solve reduced the spherical-pivot prototype residual to 0.767 kg m²/s and produced physically sensible sampled motor work/dissipation.
- The limited-joint variant initially overshot its +1.35 rad elbow stop by 43.3 mrad under a sustained internal 10 kNm test torque, failing its 30 mrad gate. Four supported additional solver iterations reduced the observed maximum overshoot to 25.7 mrad while preserving the original gate. The opposite stop overshot by 2.81 mrad. Maximum loaded pivot error was 4.59 mm.

The retained limited-joint development run measured approximately 0.00241 Ns free-articulation linear residual, 1.10 µm COM drift and 3.66 kg m²/s angular residual. These are bounded assembly observations; existing broader native contact/angular-momentum limitations remain open. Final source-matched reports take precedence over these development numbers.

The single-arm unassisted 0.25 m/s contact produced no hull collision in the face fixture. It reduced forward hull speed from 0.25 to approximately 0.109 m/s, with peak hull acceleration about 0.146 m/s² and visible angular reaction. **It did not bring the freely rotating hull to a stationary dock by itself.** Explicit timely grip and/or ordinary attitude/thruster operation remain necessary.

The 0.5, 1 and 2 m/s exploratory cases all eventually struck the hull after off-centre contact rotated or compressed the arm assembly. They preserve closed-system linear momentum and structural integrity within the numerical test bounds, but they are adverse landing results, not qualified safe approach speeds. The initial gameplay target should be at or below 0.25 m/s, and later owner testing may require a lower limit. Arms do not replace a proper retrograde burn.

## Whole native pipeline cost and bounded two-arm extension

The separate [native performance report](evidence/performance/native-performance.md) records actual authenticated Rapier `space_step` wall time, query synchronization, and controller cost for zero/one/two arms and one/two active grips. The clean benchmark source passed 146 checks, including an exact-step displacement witness, real native contact, fixed mass accounting and every-step geometric clearance between opposing arms. Its raw timing distributions and engine/native-library hashes remain in the adjacent machine-readable summary.

Three 23-second two-grip runs retained both anchors on a movable 400 t body while applying the same bounded sinusoidal extension intent. They are a physical laboratory extension witness. Two-arm player presentation, crossing targets, broad sweeping motion and owner acceptance remain unqualified.
