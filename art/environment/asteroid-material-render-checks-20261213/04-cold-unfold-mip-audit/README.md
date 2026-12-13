# Cold crust 04 · Independent mip and edge-concentration audit

**HOLD the local unfold.** The polished cut rim comes at the cost of a distinct ring of seams on its outside neighbours, and the defect survives down to the 32-pixel analytic mip. Retain stock face UVs and the deliberate fresh fracture material.

Same 54-triangle split fixture, exact [Cold Crust source](https://github.com/techrote/astromecha/tree/2ce8c5e3f0323bc38e91c697f3d0806ff666a462/art/environment/asteroid-materials-20261213/03-cold-crust) and exact 16 changed faces from the [artist UV witness](https://github.com/techrote/astromecha/tree/83986370115c145088771fcb08a8dabb971a0b5d/art/environment/asteroid-materials-20261213/04-cold-rim-unfold). No vertices, lights, texture pixels, shader samples or gameplay changed. Independently reconstructed stock dominant-axis UVs, applied the published candidate UV coordinates, and checked signed areas: no winding flips, with area ratios 1.028–1.539 on the 16 updated faces. The other 41 interior edges give identical output at every level.

| Texture mip proxy | Cut rim p95, stock → unfold | Neighbour p95, stock → unfold | Neighbour edges worse by >5 |
|---:|---:|---:|---:|
| 512 | 69.82 → 14.48 | 12.82 → 52.62 | 21 / 24 |
| 128 | 70.03 → 14.47 | 14.48 → 52.38 | 22 / 24 |
| 32 | 57.72 → 13.74 | 16.28 → 37.50 | 19 / 24 |

Proxy: box-filter in linear light, repeat wrapped bilinear samples, 15 interior samples/edge, mean absolute per-channel encoded RGB8 step (pooled 95th percentile). The all-edges view can hide this specific defect: the new seams are concentrated around the rim, not one outlier and not caused by the authored cut material alone. Same-albedo phase mismatch on the cut rim goes to zero at each mip. The two materials are intentionally different even when aligned.

**Next bounded test:** stitch a connected exterior UV island, not isolated triangles. Keep cut-edge phase pinned, add a second exterior seam constraint, require unchanged winding and a bounded Jacobian on each changed triangle, and require neighbouring p95 no worse than stock at each tested mip. If it fails, keep the deliberate stock fracture contrast. No displacement, geometry change, or permanent extra shader pass proposed.

[Analytic chart](mip-edge-chart.jpg) · [Per-edge CSV](per-edge.csv) · [Result and source hashes](report.json). To reproduce, copy the two albedos, fixture and map manifest from the pinned Cold Crust source and the JSON witness from the pinned artist experiment, then run `python audit.py` (NumPy, Pillow). These are albedo samples, not Godot screenshots, moving-camera shimmer, normal/roughness response or GPU timing. No new qualification of those properties.
