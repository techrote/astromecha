# Articulated contact and grapple locomotion 001

Experimental / Draft / HOLD. Mission started 13 December 2026 UTC.

## Source and ownership

Integrated foundation: `fc909e320978ef01087cc509ad538dcf65bb42be`, an evidence-only
descendant of qualified application `2b698b85bc4d63eb1a9f31c830ed7fe1a656a4b5`.
Application reference tree: `2c3c46ae9bf0a44eb023144e88c755d208529244`.
Assigned product branch: `renaissance/articulated-contact-grapple-locomotion-001`.
The ESDF propulsion branch was absent from the remote branch inventory at intake;
the module retains an independent control contract and does not write that branch.

Exactly three actual specialists work in independent worktrees:

| Owner | Area |
| --- | --- |
| A / articulation | Physical links, native joints, finite torque actuators, mechanical configuration and articulation experiments |
| B / grip | Contact acquisition, bounded attachment, material lifecycle and momentum experiments |
| C / gameplay | Input/HUD, ordinary-input browser scenarios, continuous recording and performance analysis |
| Parent | Scene and mass integration, cross-system qualification, CI, delivery and independent review |

## Physical authority

Godot 4.7.2 and stock Rapier3D 0.36.1 remain authenticated and authoritative.
Coordinates are metres, +X starboard, +Y up, -Z forward. Bodies are children of an
identity world root. Initial placement belongs only to explicit construction/reset.
Continuous arm/grip code may apply finite forces and torques, never prescribe
body transform or linear/angular velocity. The native solver owns contact.

Initial mechanism: one port arm with two rigid links and a physical contact pad.
Three native Generic6DOF constraints lock translation and impose bounded angular
travel; finite equal/opposite torque servos supply actuation. Four extra solver
iterations apply to the connected arm island. Native pin constraints were tried
and superseded after source inspection showed their compliance parameters were
stored but not consumed by the pinned Rapier implementation. Explicit damping
and hard-stop adverse probes are retained alongside the corrected native result.

The initial heavy assembly reserves 1,200 kg from the existing 14,000 kg budget:
650 kg upper link, 450 kg forearm, 100 kg contact pad, 12,800 kg residual hull.
Assembly COM and inertia depend on joint configuration and are measured explicitly;
the original one-body flight predicates remain separately applicable to arm-free
loadouts. The arm experiment is entered through an explicit ordinary-input reset.

## Arm contract

`gameplay/astromecha/arms/physical_arm.gd` exposes physical `hull` and
`end_effector` bodies, `pad_local`, `outward_local`, and these methods:

* `configure(hull, options)` after the arm node is in the scene.
* `shoulder_world()`, `pad_world()`, `reach_limit_m()`, `get_bodies()`.
* `set_target_world(point)` admits a bounded controller reference.
* `set_extension_input(value)` requests finite extension/retraction actuation.
* `set_enabled(value)`, `set_gripped(value)`, `snapshot()`.

A target is a reference for physical actuation, never permission to place a link.
Unreachable targets are rejected or explicitly clamped with a diagnostic reason.
Gripping retains a hull-relative arm setpoint so extension can transmit motion
through the gripped machinery rather than continuously chasing a world point.

## Grip contract

`gameplay/astromecha/arms/physical_grip.gd` exposes `configure(arm, options)`,
`refresh_candidate(optional_aim_world)`, `try_acquire()`, `release(reason)`,
`snapshot()` and `anchor_world()`. Acquisition originates at the actual pad and
requires an eligible material-bearing body within a bounded contact envelope.
Camera aim alone cannot create a grip.

The first grip is a compliant positional attachment with free rotation, allowing
a one-anchor swing. It applies capped equal/opposite forces at a common virtual
contact midpoint. Central spring force preserves pair angular balance. Damping
uses relative point velocities at that same midpoint so pair damping power is
nonpositive. Requested/delivered wrench, elastic energy, work, error and overload
are reported. This finite-capacity model must be tested with actual native bodies.

Asteroid support is stored in authored hull coordinates with body identity and
supporting cell identity. Solver-local coordinates are insufficient because
excavation can change the centre of mass and principal inertia frame. A missing
body or supporting material releases the grip before applying another force.
Unrelated excavation may preserve attachment only after support is revalidated.

## Input and presentation

Ordinary flight, independent mouse aim, camera orbit, hull controls and LMB tool
remain available. Provisional arm controls: U mode, I reach/stow, O grip/release,
brackets retract/extend, N select when a second arm exists. Backslash explicitly
resets the selected arm course. Visible console entry must make this discoverable.
The number row and ESDF keys are not allocated to arms. Existing K/L rendering
controls remain intact. No unfinished external art is required.

## Qualification and disposition

Separate analytical force accounting, native physics, browser execution,
performance, visual interpretation and owner acceptance. Preserve baseline
predicates and adverse evidence. Each exported candidate records exact commit,
tree and payload identity. Continuous ordinary-input footage is required before
claiming the minimum playable foundation. No mainline merge or selected public
evaluator replacement is authorized by this mission.
