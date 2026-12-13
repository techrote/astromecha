# Cold crust · cut-rim UV experiment (HOLD)

**Reject direct UV pinning as an asset fix.** It removes the random texture jump on all 16 cap edges without adding samples or polygons, but warps the exterior so badly that it could break the relief and normal orientation. Keep the original installed mapping unchanged.

[Exact Cold Crust source](https://github.com/techrote/astromecha/tree/2ce8c5e3f0323bc38e91c697f3d0806ff666a462/art/environment/asteroid-materials-20261213/03-cold-crust) · [Reproducer](cap_uv.py) · [Numeric record](cold-rim-probe.json) · [Proof chart](rim-probe-proof.jpg).

The stock face-UV control drops the dominant axis. The test changes only UV corner coordinates: assign the 16 rim vertices the cap's own UV on every adjacent exterior triangle, leaving all other coordinates as authored. Bilinear RGB8 samples compare the same 15 interior positions along each edge. The phase-only test uses identical albedo on both sides; the authored test retains different cut and exterior maps. This calculates sample discontinuity, not final radiance. No texture, geometry or game changes.

| Sample | Stock face UV p95 | Pinned rim p95 |
|---|---:|---:|
| Cut edge: identical albedo | 58.16 | 0.00 |
| Cut edge: actual authored maps | 69.76 | 14.49 |
| Edges outside the cut rim | 19.16 | 19.57 |

Among 26 affected exterior faces, **14 flip their UV orientation**. Their UV area ranges from **0.075× to 56.55×** the source orientation's absolute area. Phase continuity alone therefore misclassifies the candidate. The usable next test is a locally unfolded rim patch with explicit winding and bounded density, retaining a distinct cap material; reject before Godot capture if any exterior triangle is mirrored or if area leaves a sensible range. Do not reintroduce mandatory triplanar for this issue.

To reproduce, copy the exact `fixture.json`, `cold-base.png`, `cold-fracture-base.png` and `maps-manifest.json` beside the script. Run `python cap_uv.py` with NumPy and Pillow. No Godot screenshots, timing, normals, roughness response or moving shimmer verified in this pass. The previous stock Godot material and capture harness is in [trial 02](https://github.com/techrote/astromecha/tree/3f9216f913f95644d86b21cb33418c22ef69a7db/art/environment/asteroid-material-render-checks-20261213/02-metal-triplanar).
