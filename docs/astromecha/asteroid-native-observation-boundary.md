# Native inertia observation boundary

Status: retained backend observation, not blanket angular-momentum admission.
Godot 4.7.2 / stock Rapier 0.36.1 remains the selected runtime.

## Finding and bounded handling

The asteroid implementation computes its full material tensor from actual
polyhedral volume, rotates its rigid body into a principal frame, and supplies
explicit native inertia. Independent immediate torque-impulse probes agree with
that authored tensor. The implementation does not use the native inverse-inertia
getter as the authority for its fragmentation ledger.

The pinned wrapper's `update_mass_properties()` builds the reported inverse
tensor using a geometry-derived principal frame together with the supplied custom
diagonal inertia. Its force/mass publication path separately supplies the custom
values to the native solver. This can make the getter wrong when the custom
principal values are in a different order from the geometry-derived eigenvalues.
The direct-state getter then rotates that cached tensor into world coordinates.
These paths are visible in the pinned
[body implementation](https://github.com/appsinacup/godot-rapier-physics/blob/7bd25b62de20078419f059e6a157df5ded350902/src/bodies/rapier_body.rs)
and [direct-state implementation](https://github.com/appsinacup/godot-rapier-physics/blob/7bd25b62de20078419f059e6a157df5ded350902/src/bodies/rapier_direct_body_state_impl.rs).

ASTROMECHA now orders the material principal values and corresponding axes
canonically, without changing the physical full tensor or world material pose.
This substantially reduces the discrepancy. It does not turn the getter into
an exact physical oracle: small discrepancies remain. No native binary or donor
module has been modified to obtain this result.

## Retained evidence

`asteroid-native-inertia-unsorted-observation.json` preserves the original
development observation with unsorted axes. It contains strict getter failures
alongside measured native torque-response errors. It is an intermediate,
uncommitted development measurement, not the final candidate's qualification.

The final `asteroid_test.gd` retains the same getter predicate: relative tensor
error below `3e-5`. Failed observations remain explicitly marked `passed: false`
in `adverse_observations`; `native_inverse_inertia_getter_qualified` remains false
when any such observation fails. These rows are not counted as passing checks.

Physical admission is tested independently: actual native mass after elapsed
steps, actual angular-velocity response to an impulse, material mass/COM/full
inertia partition, instantaneous split momentum, actual supplied tool impulse,
equal/opposite fracture release, and sustained total linear momentum. The
rotating/colliding specimen also reports its sustained angular residual without
claiming universal contact conservation.

The main report must keep those boundaries explicit. A passing material-custody
suite does not close the inherited collision/CCD or general angular-momentum
failures under `docs/physics/`. Hosted timing and scripted input likewise do not
constitute owner control-feel or owner-hardware acceptance.
