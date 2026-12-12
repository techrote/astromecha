# Pathfinder Arc 01: expand the service-path check to the whole actor

This independently checks the [09:39 artist service path](https://github.com/techrote/astromecha/commit/d3694da844e6effb105eb15ceb12ccf11a40889b) against all render-visible meshes on the exact original [AC-74 Pathfinder source](https://github.com/techrote/astromecha/blob/4926e65eed99290d758e4f47fd9d97627887cfd9/art/actors/asterion/2026-12-12T0739Z-ac74-pathfinder/pathfinder.blend), blob `6b8d8f3bb3ea552b98a3301ec89c8a3c19bedf53`. No artist file changed. Frame 1, same world pose on release, +X/+Z normalized translation to a 1.25 m park. 18 moving meshes and 149 visible retained meshes; Blender evaluated triangle-surface overlap at 251 offsets 5 mm apart. The inward 0.20 m adverse control detects 24 pairs.

**The seated exit is not a clear whole-actor path.** Six pairs are already in contact at rest and some persist as the part is extracted. There are no new pair identities on the outward path, but the broad shell/trim versus the strut or stop remains caught past the first 25 mm. Last sampled contact is at 0.210 m; all samples from 0.215 m through park are clear. Parked carrier pitches from −9° through +9° in 1° steps retain zero intersections.

| Pair | Last sampled overlap (m) |
|---|---:|
| Cap of separable ring root / Cap of separable ring root.007 | 0.020 |
| Cap of separable ring root.001 / Cap of separable ring root.002 | 0.020 |
| Closed ivory ring segment / Independent carrier strut | 0.105 |
| Closed ivory ring segment / Carrier machined stop | 0.210 |
| Front pale marbled rim rail / Independent carrier strut | 0.085 |
| Front pale marbled rim rail / Carrier machined stop | 0.180 |

Next: distinguish a deliberate removable keeper from the carrier strut. Before using this route for animation, test a short alternate release direction or a discrete keeper release, then repeat the same six-pair witness. This is discrete mesh-surface testing, not continuous collision, contact force or gameplay validation. Reproduce with Blender 4.3.2: `blender -b source.blend -t 3 --python-exit-code 1 --python audit.py`. See [receipt](receipt.json) and [script](audit.py).
