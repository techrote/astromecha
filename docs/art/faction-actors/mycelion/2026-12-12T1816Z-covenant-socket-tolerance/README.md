# Covenant grab socket: axial offset before visual contact

**Keep the independent 30 mm radius proxy centered.** On [pinned fallback GLB](https://github.com/techrote/astromecha/blob/8990ca57b8ac2462687bb90898b1d6d426ebe5bb/art/actors/mycelion/2026-12-12T1348Z-covenant-profile-review-glb/fallback.glb) blob `1e2deb6a99cf8482325206f2d9eb19ce6b33f325`, retested the [prior 243-pose center](https://github.com/techrote/astromecha/commit/d247fb303c9d5d5c36f05483b377e748b67f3872) on a 507-pose grid with 19 single-axis placement cases (9,633 pose/offset witnesses). Wrist-local center is approximately (0,+.190,0) m, in Blender's reimported axes, not a Godot socket spec.

| Single-axis probe | Nearest surface | Fails with a 30 mm sphere |
|---|---:|---:|
| Center | 36.66 mm | 0/507 |
| ±3 mm along local X | 33.66 mm | 0/507 each |
| ±6 mm along local X | 30.66 mm | 0/507 each |
| ±9 mm along local X | 27.66 mm | 39/507 each |
| ±9 mm along local Y or Z | ≥36.66 mm | 0/507 each |

Even ±3 mm along X fails a 36 mm sphere in 39/507 poses per direction. Treat ±6 mm as a sampled near-limit, not placement tolerance for production; start with 30 mm centered and author the marker in the actual GLB hierarchy. Next confirm axis/version on target import and test combined offsets / insertion separately. No physical grasp or swept-volume claim. Geometry unchanged.

Blender 4.3.2: save pinned GLB as covenant.glb, run the [offset fixture](offsets.py), see [all offset statistics](offsets.json). Exact nearest triangles with inside positive control, plus world-AABB filter against 248 secondary visual meshes.
