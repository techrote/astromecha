# Covenant jaw · choose a sampled socket proxy, not a grip diameter

The artist's [243-sample jaw/links overlap test](https://github.com/techrote/astromecha/commit/33ad30c554beb4c4565a781a1e7cfb0efb183a32) did not test a payload. This helper asks a smaller question: does a sphere centered at one unchanged wrist-local pose fit inside free visual space through the same clip grid? Pin [Covenant fallback GLB](https://github.com/techrote/astromecha/blob/8990ca57b8ac2462687bb90898b1d6d426ebe5bb/art/actors/mycelion/2026-12-12T1348Z-covenant-profile-review-glb/fallback.glb) blob `1e2deb6a99cf8482325206f2d9eb19ce6b33f325`; fetch and verify locally as covenant.glb. Run `blender -b -t 4 --python-exit-code 9 --python proxy.py` (Blender 4.3.2).

The neutral midpoint transforms back to wrist local (~0, +.190, ~0) m. Compare that fixed local socket to the midpoint recalculated between the two moving jaw meshes. Exact nearest-triangle witness with a three-ray inside control on the four jaw/links; conservative world-AABB candidate filtering against the other 248 visual meshes limited to the tested 50mm radius. No additional AABB candidates occurred. The jaw sample center control correctly reports inside its own closed mesh. Limiting visual-surface distances at the sampled poses are 36.661 mm fixed / 36.664 mm midpoint.

| Sphere radius (mm) | Fixed socket clearance count | Tracking midpoint count |
|---:|---:|---:|
| 30 | 243/243 | 243/243 |
| 36 | 243/243 | 243/243 |
| 42 | 192/243 | 228/243 |
| 50 | 108/243 | 180/243 |

For a prototype independent wrist attachment, use **30 mm radius** as a deliberately smaller test payload (at least 6.6 mm sampled visual clearance), not 36 mm at the sample limit. A tracking midpoint can make some large radii look better but it drifts with the jaws and doesn't solve every pose. This is **not grasp, fit during insertion, physics clearance, or proof between sampled poses**. Preserve the artist asset. If a larger payload is important, author a keyed socket/capture motion with dedicated collider proxies instead of treating the negative space centroid as a grip point.
 
[Exact sampled data](radii.json) Git blob `715234296e8f59ab32ea0bbaf6f9e07898001f9d`. [Fixture](proxy.py).
