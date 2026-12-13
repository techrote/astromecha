# Cold Crust 05 · connected one-hop stitch

**HOLD. Keep the three stock PBR sets unchanged.** This pass tried fixing the [local unfold's displaced seams](https://github.com/techrote/astromecha/tree/26d3690896cda890c539152d592ad96a5c23cf0a/art/environment/asteroid-material-render-checks-20261213/04-cold-unfold-mip-audit), not making a fourth material. It jointly adjusts UV corners on the connected one-hop exterior band (26 faces), with 32 exact cut-rim pins and stock UVs beyond the band. Edge equations use a single repeat-tile offset per edge; weighting sweeps internal matching versus preserving the existing chart and samples five step sizes. No geometry, texture, or shader changes.

Of 120 fits, eight kept all signed area ratios in [0.5, 2]. None passed both seam conditions: phase continuity at the rim and no increase in p95 exterior seam step in either the full non-rim set or the connected-band exterior. The best feasible fit, in worst-exterior-excess terms, had no winding flips and area ratios 0.908–1.822, but still visibly risks displaced seams. Picking a different compromise in this search is not validation.

| Proxy texture size | Authored cut rim, stock → best | Connected band exterior, stock → best |
|---:|---:|---:|
| 512 | 69.82 → 14.48 | 19.53 → 49.03 |
| 128 | 70.03 → 14.47 | 20.55 → 51.41 |
| 32 | 57.72 → 13.74 | 17.25 → 36.53 |

Scores are encoded-RGB8 95th-percentile mean-channel steps; linear-light box mips and repeat-wrapped bilinear lookup match the independent audit. The band is broader than that audit's original touched-neighbour subgroup; compare this table's matched stock and fit columns, not the two subgroup scores. This is not a Godot frame, normal/roughness test, or a shimmer/timing measurement. Keep deliberate separation between crust and fresh fracture. If a real rendered flyby shows that the stock seam needs repair, compare one offline object-space bake that preserves the authored fracture boundary on the same mesh. Do not ship this UV candidate.

[Chart](exterior-seam-chart.jpg) · [Reproducible sweep and selected held UVs](connected-result.json). To rerun, stage the [exact fixture, manifest, two albedos](https://github.com/techrote/astromecha/tree/2ce8c5e3f0323bc38e91c697f3d0806ff666a462/art/environment/asteroid-materials-20261213/03-cold-crust) and the [exact prior UV witness](https://github.com/techrote/astromecha/blob/83986370115c145088771fcb08a8dabb971a0b5d/art/environment/asteroid-materials-20261213/04-cold-rim-unfold/cold-unfold-probe.json), save the pinned independent audit's `audit.py` as `mip-oracle.py`, then run `OPENBLAS_NUM_THREADS=1 python connected.py` from the directory. Requires NumPy and Pillow.
