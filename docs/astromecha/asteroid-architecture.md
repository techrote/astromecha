# Asteroid field and excavation contract

ASTROMECHA 001 uses actual convex material cells. An attached asteroid is one
Rapier rigid body with a compound collision shape. A detached piece takes custody
of its original cells, their geometry and their mass. The remaining body loses
those same cells. No replacement debris is invented, and there is no hidden
distance or lifetime deletion of significant fragments.

## Representation and scale

`fracture_geometry.gd` creates a seeded irregular convex outer hull, then clips
Voronoi cells against that hull. The cells tile the material volume. Their shared
faces carry neighbour IDs; internal faces are hidden until the neighbouring
material leaves. A strike therefore changes the actual visible silhouette and
collision representation. The remaining parent can be struck repeatedly, and a
disconnected island becomes another physical body rather than remaining attached
through an invisible bond.

One mesh per asteroid draws only exposed faces. Each material cell supplies one
convex collision shape. Fracturing redistributes these shapes among bodies; it
does not multiply the total material-cell count. Small distant rocks start with
coarser cell counts. All current rocks still have physical collision authority.

| Configuration | Value |
| --- | --- |
| Default seed | `1701` |
| Density options | `sparse`, `standard`, `dense` |
| Standard initial field | 26 physical asteroids; 10 curated formations/rocks plus 16 seeded additions |
| Main excavation body | The Anvil, at approximately `(0, 0, -140)` metres; radii `(28, 23, 26)` metres; 88 cells |
| Distant landmarks | Cathedral, Iron Crown, Turning Stone, Underway |
| Gap formation | Needle Gate, centre approximately `(100, 4, -270)` metres |
| Material density parameter | 650 kg/m³, a porous rubble/ice gameplay proxy |
| Additional fragment limit | 96 rigid bodies |
| Total physical material-cell limit | 1024 cells, including refinements |
| Detached-chunk subdivision | Four exact-volume children; at most two levels; source volume at least 12 m³ |
| Default physics | 60 Hz, zero gravity, explicitly zero linear/angular damping |

This is a bounded representation, with a convex parent envelope and precomputed
fracture cells. It does not implement arbitrary mesh booleans, ductile material
failure, fine powder, gravitational attraction, or real rock-fracture calibration.
The parameters are explicit gameplay choices. Large asteroid chunks can weigh
hundreds of tonnes and respond accordingly.

A detached single-cell chunk can be worked further. Its exact existing convex
volume is partitioned into four seeded connected subcells, through the same
clipping and mass-integration path. This refinement has at most two levels and
requires at least 12 m³ of source material. It lets the player work an obstructing
piece into smaller physical objects. The body and material-cell budgets apply
before native mutation. If subdivision/separation cannot be admitted, the exact
unsplit chunk stays present. Smallest retained pieces can still be pushed; they do
not disappear when the bounded fracture resolution is exhausted.

## Physical transfer

Each convex cell's volume, centroid and full inertia tensor come from tetrahedral
integrals of its actual polyhedron. Combining cells uses the parallel-axis theorem.
The native body follows a principal inertia frame; visual and collision geometry
stay in a stable authored hull frame. A new principal frame after excavation must
not move any material in world space.

At the split instant, each resulting body's COM velocity is inherited from the
previous rigid velocity field:

`v_new = v_old + omega_old.cross(COM_new - COM_old)`

Each piece retains the previous angular velocity. Combined mass and full inertia
then preserve the pre-split linear and angular momentum. These one-time state
assignments are explicit mass-custody transactions. Ordinary motion remains
solver-owned; there is no flight velocity clamp or pose correction.

The pinned Rapier mass-publication workaround is retained locally: flush the new
transform, reset native mass properties, restore explicit mass/COM/inertia, then
apply a zero impulse to force the pending native publication. This is synchronous,
with no elapsed physics tick and no physical impulse introduced.

## Tool energy and momentum

`apply_tool_hit(hit, shot)` is the single destruction authority. `hit` is an actual
3D ray result. The tool supplies world impulse, pulse energy, radius and mode.
The field applies the target impulse exactly once at the physical hit point. The
tool/presentation module separately applies the opposite shooter reaction at its
mounted firing origin.

The current damage threshold is `max(180000, 14500 * volume_m3^(2/3))` joules per
cell. Most pulse damage goes to the directly hit cell; a small spatially local
share can reach exposed neighbouring cells. A heavy pulse can detach up to three
directly damaged cells. The light excavation pulse can detach one. A newly
disconnected island also separates, subject to the same overall body cap.

Ninety-two percent of pulse energy enters an irreversible fracture-work index.
At most eight percent of the current pulse is reserved for an explicitly
stylised separation release. If material detaches, equal and opposite impulses
at a common world point exchange momentum between the parent and each chunk.
The impulse magnitude is solved from the two bodies' inverse effective mass and
their current relative velocity, so the kinetic-energy increase matches that
release budget. The rest is recorded as dissipated fracture/heat work. This is
separate from the tool's external impulse; it is not an unexplained explosion.

At the fragment cap, new separation is refused and the material remains owned by
the current body. The impact still supplies its physical impulse. The receipt
reports `fragment_capacity_reached_material_retained`, which the ordinary HUD
can display. Explicit field regeneration is a reset boundary and clears the
previous scene; that operation is distinct from automatic debris management.

## Interfaces

`asteroid_field.gd` exposes:

- `generate(seed_value, density)` for an explicit deterministic field reset.
- `get_landmarks()` for stable IDs, names, live positions, radii and body handles.
- `get_stats()` for bodies, cells, fragments, represented mass and event costs.
- `apply_tool_hit(hit, shot)` for local damage and physical target impulses.
- `material_detached(receipt)` and `field_generated(seed, density)` signals.

Receipts include transferred mass, detached bodies and cell counts, damage
fraction, supplied impulse/energy, fracture-release energy, dissipation, material
custody residuals and event cost. They are observations of the same ordinary
application path, not a separate fracture laboratory.

`newly_excavated_mass_kg` counts material first removed from an original asteroid.
`reworked_mass_kg` reports subsequent separation of material already detached.
The ordinary EXCAVATED total uses the former, so chipping the same tonne again
does not create another tonne in the progress or mass ledger.

`asteroid_body.gd` exposes the authored hull transform, COM, full world inertia,
native velocity reads, cell/shape mapping and momentum snapshots. Immediate
post-impulse observations use `PhysicsServer3D` velocity reads because the
`RigidBody3D` Node's cached getter can still contain its pre-impulse value until
the next synchronization.

## Qualification boundaries

Run the executable ordinary-path suite with the authenticated dependencies:

```sh
godot --headless --path . --script res://tests/astromecha/asteroid_test.gd
```

The suite checks analytic volume/inertia, deterministic tiling, positive inertia,
real collision ownership, local and repeated separation, rotating COM transfer,
explicit tool/release momentum, energy accounting, capacity refusal, persistent
debris, native post-step mass properties, and bounded initial field complexity.
Set `ASTROMECHA_ASTEROID_RESULT` to a JSON output path to preserve the full receipt.

Two additional executable witnesses cover integration and full load:

```sh
godot --headless --path . --script res://tests/astromecha/asteroid_mounted_test.gd
godot --headless --path . --script res://tests/astromecha/asteroid_stress_test.gd
```

The mounted witness fires eight real muzzle rays at finite cadence through the
ordinary rig, including repeated shots into an obstructing detached piece and
new strikes on the remaining parent. It preserves the 14-degree gimbal limit and
finite recoil/braking. The stress witness uses labelled scripted external tool
origins, actual native ray queries and the production strike path. It fills the
96-fragment budget, verifies further refusals, and retains every significant
piece for another 600 native ticks. Its timing monitor is explicitly separate
from a render/GPU or human-flight claim.

The shared stress implementation is `asteroid_stress_probe.gd`, a Node exposing
`run(existing_field = null)`. The source SceneTree wrapper creates an owned field;
the ordinary application can instead pass its already generated field through
`--astromecha-stress`. The latter is the portable release qualification entry:
it does not depend on the editor's `--script` command and does not duplicate or
regenerate the application's field. Reports identify `execution_entry` and
`is_exported` so those two execution paths cannot be confused.

Inherited high-speed opposing dynamic CCD and angular-momentum evidence remains
under `docs/physics/`. No claim of universal collision or arbitrary rotating
contact qualification is made. Asteroid drift and initial rotation are slow;
near-surface craft operation should use precision assistance and anticipate
braking. Hosted timings describe that host and are not owner-hardware 60 FPS
acceptance.
