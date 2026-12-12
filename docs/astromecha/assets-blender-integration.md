# ASTROMECHA — Blender asset integration

The industrial mecha is deliberately replaceable artwork. The 14 tonne spacecraft,
its inertia, collision envelope, actuator positions and flight code belong to
`gameplay/astromecha/flight/`. An imported mesh does not silently change any of them.

## Minimal working handoff

Create a Godot wrapper scene at **`res://content/astromecha/mecha.tscn`**, containing
your imported `.glb`/`.gltf` scene and the three required named attachment nodes
below. The ordinary application detects that wrapper automatically. No change to
the flight controller, tool, HUD or camera is required. Alternatively assign a
`PackedScene` to `mecha_visual.gd.external_visual_scene` before its `build()` call.

The wrapper must have a `Node3D` root and remain visual: no `RigidBody3D`,
`StaticBody3D`, `Area3D`, `CollisionShape3D` or `Joint3D` descendants. Those belong to
the separate physical component configuration. An incomplete or physically
conflicting wrapper leaves the functional placeholder in place and reports the
reason. There is no required final mesh topology, material naming scheme, skeleton
layout or object-count target. Artists may use a single skinned mesh, separate
mechanical pieces, ordinary animation players or a combination.

| Required node name | Purpose |
|---|---|
| `HP_tool_mount` | The neutral excavation-tool pivot and direction calculation origin |
| `HP_tool_muzzle` | The real shot/recoil application point; follows tool articulation |
| `HP_camera_target` | The local point followed by the independent chase camera |

`Marker3D` nodes are convenient, but any `Node3D` with the exact name works. For
the current limited aiming animation, expose a `Node3D` named **`ToolGimbal`** with
the muzzle beneath it. It receives the tool's hull-local rotation. Its neutral
orientation should be identity, aiming down local **−Z**. An optional child
**`RecoilSlideArtwork`** supplies the small visible recoil slide; its neutral local
position is zero. The recoil slide is artwork, not a separately simulated arm.
The entire craft currently carries authored aggregate mass and inertia.

## Coordinate and scale convention

Use metres and a coherent hull frame: **+X right/starboard, +Y up/dorsal, −Z forward**
after import into Godot. The origin is the configured hull reference, currently also
the spacecraft centre of mass. Import scale should be one. In a conventional
Blender scene with Z up, authoring the nose along +Y normally gives Godot's −Z
forward after the glTF coordinate conversion; verify the imported axes using the
three required markers rather than applying a second conversion blindly.

The placeholder spans roughly eight metres across its shoulder/RCS frame, six
metres vertically, and eight metres from tool to main-engine exits. Those dimensions
communicate the current collision envelope; they are a reference, not a demand
that every later craft share this silhouette. A different-sized craft should ship
with an explicitly reviewed physical configuration instead of deriving its mass
or collider from mesh bounds automatically.

The main engines currently act at `(−1.36, 0, 4.0)` and `(1.36, 0, 4.0)` metres and
produce force along −Z. Twenty-four reaction-control nozzles occupy the eight
corners `x = ±3.86`, `y = ±2.45`, `z = ±2.10`, with one nozzle for each relevant
signed axis. Their exhaust points opposite the force direction. Actual nozzle
outputs arrive through the flight telemetry; the visual adapter builds feedback
at those physical positions, including on an imported craft.

## Optional attachment vocabulary

The placeholder provides these further attachment nodes for future equipment.
They do not imply that independent mechanical simulation, docking or sail cloth
has already been implemented in this new game scene.

| Node | Current hull-local position in metres | Intended use |
|---|---|---|
| `HP_manipulator` | `(−3.15, −1.5, −3.3)` | Left-arm clamp/tool endpoint |
| `HP_shoulder_port` | `(−3.1, 0.05, 0)` | Port arm articulation reference |
| `HP_shoulder_starboard` | `(3.1, 0.05, 0)` | Starboard arm articulation reference |
| `HP_main_port` | `(−1.36, 0, 4.0)` | Port main engine artwork |
| `HP_main_starboard` | `(1.36, 0, 4.0)` | Starboard main engine artwork |
| `HP_docking` | `(0, −3.0, 0.1)` | Ventral docking interface |
| `HP_deployable_dorsal` | `(0, 2.7, 1.1)` | Mast, folded sail or antenna assembly |
| `HP_deployable_port` | `(−2.1, 1.4, 1.5)` | Port deployable module |
| `HP_deployable_starboard` | `(2.1, 1.4, 1.5)` | Starboard deployable module |

The adapter also creates stable `HP_thruster_main_port`,
`HP_thruster_main_starboard` and `HP_thruster_rcs_00` through
`HP_thruster_rcs_23` nodes from the actual actuator telemetry. These represent
physical engine locations; they are separate from artist-authored optional nodes.

The default tool pivot is `(3.15, −1.35, −0.65)` and its neutral muzzle is 3.1 metres
farther along local −Z. The default gimbal has a bounded 35-degree cone. Out-of-arc shots are inhibited; verify barrel clearance across that forward cone. Changing the authored
muzzle location changes recoil leverage because the ordinary shot uses that
point; qualify the resulting handling when changing it.

## Presentation interfaces and evidence

`mecha_visual.gd` supplies `get_hardpoint()`, `set_tool_direction()`,
`tool_fired()` and `update_visuals()`. `player_rig.gd` owns the camera, input and
UI; `blast_tool.gd` owns fixed-tick firing and shooter recoil. Asteroid damage is
owned exclusively by the world module. None of these visual scripts writes the
spacecraft's pose or velocity.

The placeholder uses original procedural geometry and materials and procedural
machinery audio, with no external concept-art or audio licensing dependency.
The rendered presentation preview includes a three-quarter view, the standard
chase view, the full controls reference and both sections of the scrollable flight
console. Generate it with `tests/astromecha/presentation_preview.gd` using the
parent's rendered qualification harness. Those images document the current
functional placeholder; they are not final art-direction approval.
