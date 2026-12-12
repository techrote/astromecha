# Synthara Concord · MYR-9 Hiveframe

Draft/HOLD actor asset for ASTROMECHA: a legless orbital cultivation rig with layered teal and ivory ceramic, a broad copper-rimmed bell, and violet growth visible through an articulated carapace. Original 3D geometry, no concept-image textures or baked studio lighting. [Helper design](https://github.com/techrote/astromecha/commit/cd45adbd2df7002d8f19e1f0a442d6f8671adf59).

![Assembled Hiveframe](hero.jpg)

- [Editable Blender source](hiveframe.blend) · [actor GLB](hiveframe.glb) · [alternate service cassette GLB](service-cassette.glb) · [rebuild script](hiveframe.py).
- [Eight inspection views](inspection.jpg), read left to right: front oblique, rear with shells open, orthographic front, orthographic side, underside, spare seated, breakaway, stripped core. Cycles 52 samples; studio lights and cameras are kept out of both GLBs. Arm, bell and petal poses are demonstration actions, not forced runtime animations.
- [Asset manifest](asset.json) · [SHA-256](SHA256SUMS) · [Blender clearance check](reopen.txt) · [Godot 4.7.2 check](import-test/results.txt).

### Interface

Blender metres, +Y forward and +Z up; Godot −Z forward and +Y up. 141 mesh nodes, 17,422 source faces, 33,240 exported triangles, 22 independent actions. Two articulated tool bows have shoulders/elbows/wrists and either clamp pads or a cultivation auger. Upper shell petals lift independently; the bell has independent yaw and pitch. The dorsal flower tilts and its seven diaphragm panels have independent fold actions. The sealed violet growth cassette and all major shell/tool groups have named detach roots. The central hull, closed support rails and couplings remain when stripped. The service cassette snaps to Mount_bioreactor at Godot (0, 0.68, 0.28) m; mount identity is not part of the live game API.

Keep one visual owner per part. If detaching a parent in the game, carry any still-attached children with it rather than instantiating them again. Scene mount and pivot transforms in the asset are real; mass, momentum, compound collision, chase-camera or tool-FX markers, and gameplay integration are not qualified here. The game needs a wrapper that maps its own marker contract before admitting the asset rather than silently using a placeholder. No source game files changed.

### Reproduce and limits

Run Blender 4.3.2: `blender -b --python-exit-code 3 --python hiveframe.py`. Reopen test: `blender -b hiveframe.blend --python-exit-code 3 --python reopen.py`. Individual meshes passed the closed edge-incidence check. An early raw-surface sweep caught an intersection at closure; the cassette was narrowed, and the principal shell/capsule overlap check then passed at 23 sampled frames. That check excludes detailing, bevel expansion and between-sample motion. The Blender build checked world-transform retention on all eleven detach roots at a non-neutral pose. Godot test ran a real imported petal animation, reparented its enclosing root without moving the animating child in world space, and seated the spare exactly. To repeat, copy both root-level GLBs into import-test and run `godot --headless --path import-test --script verify.gd`. No live gameplay or impact test was run.
