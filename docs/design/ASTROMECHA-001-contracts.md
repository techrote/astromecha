# ASTROMECHA 001 implementation contracts

Mission: INERTIAL-MECHA-FLIGHT-AND-ASTEROID-GAMEPLAY-001. Draft / HOLD.
Initial source: `bffbec9367ed7c1b5cc8e444d320a2b7406580be`.

## Authority and coordinates

Godot 4.7.2 / stock Rapier 0.36.1, metres, kilograms, seconds, newtons.
Craft axes: +X starboard, +Y dorsal, -Z forward. Authored geometry and hardpoints
use that frame. Rigid bodies are children of an identity world root. Presentation
does not write physical pose or velocity. Initial conditions, respawn and explicit
mass-transfer transactions are distinguished from continuous force-driven flight.
No hidden physical damping, speed clamps, or backend substitution.

## Owned modules

* Specialist A: `gameplay/astromecha/flight/`, `tests/astromecha/flight*`,
  `docs/astromecha/flight*`. Owns spacecraft rigid body, finite actuators, handling
  profiles and assistance. Does not poll player input or build the main scene.
* Specialist B: `gameplay/astromecha/world/`, `tests/astromecha/asteroid*`,
  `docs/astromecha/asteroid*`. Owns field generation, asteroid bodies, damage,
  fragmentation and physical mass accounting.
* Specialist C: `presentation/astromecha/`, `tests/astromecha/presentation*`,
  `docs/astromecha/assets*`, `docs/astromecha/controls*`. Owns player input,
  camera, craft visual, tool, HUD, options and feedback.
* Parent: main scene/orchestration, packaging, CI, cross-system tests, reports,
  integration fixes agreed with the file owner. Preserve historical donor files.

## Flight API

`gameplay/astromecha/flight/mecha_body.gd` extends RigidBody3D.
`configure(profile_id: String = "industrial")`, `set_flight_mode(mode: String)`,
`submit_command(command: Dictionary) -> Dictionary`, `get_telemetry() -> Dictionary`.
Modes: `manual`, `assisted`, `precision`.
Command fields: `translation: Vector3` local [-1,1], `rotation: Vector3` local
right-handed [-1,1], `main_throttle: float` [0,1], `brake: bool`, optional
`generation: int`, `sequence: int`. Inputs register immediately; spool belongs to
physical actuators. Optional independent `translation_assist`, `rotation_assist`.
Telemetry includes mass, velocity, angular velocity, mode, profile, main throttle,
requested/delivered local force and torque, stopping estimate and `thrusters` array
with local position/direction, group, demand and actual output.

## Field and strike API

`gameplay/astromecha/world/asteroid_field.gd` extends Node3D.
`generate(seed_value: int = 1701, density: String = "standard")`,
`apply_tool_hit(hit: Dictionary, shot: Dictionary) -> Dictionary`,
`get_stats() -> Dictionary`, `get_landmarks() -> Array`.
`hit` is an ordinary PhysicsDirectSpaceState3D ray result. `shot` contains
`impulse_world_ns: Vector3`, `energy_j: float`, `radius_m: float`, `mode: String`,
and optional `source_body`. World owns applying target impulse exactly once.
Tool owns shooter reaction exactly once at its physical hardpoint.
Return a receipt including `hit`, `detached_count`, `detached_mass_kg`, impact
position, supplied impulse, and a reason if capacity prevents further detachment.
Mass remains represented when capacity is reached. Significant debris is never
silently deleted. Deterministic seed reproduces initial geometry and arrangement.

## Presentation API

`presentation/astromecha/player_rig.gd` extends Node3D and exposes
`setup(ship: RigidBody3D, field: Node3D)`, `get_camera() -> Camera3D`,
`get_status() -> Dictionary`. It creates the visual child of the ship, camera,
input, HUD/settings and mounted tool. Inputs are sampled on physics ticks, sent
only through submit_command; tool queries and damage are admitted on physics ticks.
Physical origin for tools is a mount; camera reticle defines a limited gimbal aim.
Mouse/camera sensitivity and distance, handling modes, meaningful profiles and
environment density remain accessible in ordinary gameplay.

## Initial scene envelope

Spawn craft at (0,0,45), facing -Z, with a clear approach corridor. Curated large
excavation asteroid near (0,0,-140), turning/gap formation and distant landmarks.
Avoid forcing a collision or a blank view at startup. Field spans roughly a
kilometre, with interesting working areas separated by tens to hundreds of metres.
Main scene parent: `scenes/astromecha/asteroid_run.tscn`.

## Evidence

Numerical tests identify backend and exact engine. Human feel acceptance remains
owner-only. Headless/hosted rendering does not establish Windows owner 60 FPS.
Keep old adverse predicates and results intact, and record any new operating
envelope rather than relabelling a backend defect as a passing general claim.
