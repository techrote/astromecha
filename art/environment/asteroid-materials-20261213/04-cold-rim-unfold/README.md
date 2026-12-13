# Cold crust 04 · local cut-rim unfold

**Hold this mapping.** The cut edge itself is much better, and the orientation flips from the first approach are gone, but the discontinuity largely moves out onto adjacent hull edges. The stock material and file set remain unchanged.

This test reuses [exact Cold Crust](https://github.com/techrote/astromecha/tree/2ce8c5e3f0323bc38e91c697f3d0806ff666a462/art/environment/asteroid-materials-20261213/03-cold-crust) and the [independent rejected direct-pin test](https://github.com/techrote/astromecha/tree/bbca250d6f07f8bfc8a0736a8bd76683f57b3100/art/environment/asteroid-material-render-checks-20261213/03-cold-cap-uv). Only the 16 exterior triangles with a cap edge are changed. Pin the UV edge endpoints to the cap, place the third point by model-space projection and distance to the edge, and choose the side to maintain each triangle's original UV winding. The cap, all vertex positions, material IDs and the 54 triangles are held fixed. No extra shader samples.

| Comparison | Face UV | Local unfold |
|---|---:|---:|
| Phase-only cut edge p95 | 58.16 | 0.00 |
| Authored cut edge p95 | 69.76 | 14.49 |
| Outside cut, p95 | 19.16 | 36.98 |
| Mirrored updated faces | 0 | 0 |
| UV area ratio on the sixteen affected triangles | 1× | 1.028–1.539× |

[Numeric witness with exact candidate UVs](cold-unfold-probe.json) · [Comparison chart](unfold-probe-proof.jpg). Stats are the mean channel step per bilinearly sampled RGB8 texel pair, p95 across 240 cut-edge or 975 other samples. This is **analytic albedo only**. Normal response, motion shimmer, Godot frame appearance and timing are not established. Next bounded experiment is an island-level stitch against a second edge with a checked Jacobian; no more isolated triangle remaps. If it cannot keep the outside seam at baseline, prefer stock mapping and the intentionally different fracture colour.

To reproduce place the exact cold exterior/cap albedos, manifest and fixture into this directory temporarily and run `python unfold.py` with NumPy and Pillow.
