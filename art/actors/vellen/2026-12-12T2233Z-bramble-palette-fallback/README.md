# V-63 Bramble · restore the exported faction palette

The corrected Blender exterior was dark gunmetal with ivory cheeks and orange hazard paint, but the prior GLB imported much of it as white/grey. Six Blender Base Color inputs have procedural links that were not carried into the export; they landed without a base-color texture or meaningful scalar color. This explains a conspicuous export mismatch separately from original model/art-direction feedback.

[Matched cameras](parity-comparison.jpg): editable Blender source on the left, published GLB center, repaired palette variant on the right. Hero, front, side from top to bottom. All share the same scene lights and camera, Blender 4.3.2, frame 1, 640×480, 12 Cycles samples. This is a low-cost constant-color fallback, not a procedural texture bake or gameplay acceptance.

| View | 8-bit RGB error before | After | Silhouette IoU unchanged |
|---|---:|---:|---:|
| Hero | 63.56 | 18.32 | 97.53% |
| Front | 64.63 | 20.70 | 98.52% |
| Side | 50.44 | 13.50 | 98.82% |

Palette preview [GLB](bramble-palette-preview.glb), SHA-256 `8c3b2d9a188308e8b973eadc61adb5d5ec8575bc34af4e7795b722bbfa596dfc`. Exactly six named PBR base color factors changed; all other parsed JSON and the complete GLB binary chunk compare exact, including geometry and animation data. A little silhouette difference versus editable source already exists and is unchanged by this patch. Weathering/microdetail and gameplay not qualified; keep optional pending original look review, texture-bake exploration and actual game integration.

Reproduce with unchanged [editable source](https://github.com/techrote/astromecha/commit/fcf070446aab0722cd5fa4d055b121d45ae9e889) blob `d77a4ba714d1b2efc0cf3e55cad11c52314bb285` named `vellen-fidelity.blend` and [corrected-body GLB](https://github.com/techrote/astromecha/tree/f23ab2776920dfcf68d002b21d90891628f32719/art/actors/vellen/2026-12-12T1233Z-bramble-corrected-body-export) blob `2f95a33c37bae37a0316a91c7ab4c9c72e41b7c1` named `bramble-review.glb`. Run `blender -b vellen-fidelity.blend -t 2 -P restore_palette.py`, `blender -b vellen-fidelity.blend -t 4 -P parity.py`, then `python measure.py`. The full editable source remains in its previous pinned packet and is not modified here. No reference art is distributed.

- `parity-comparison.jpg` blob `a0d556d5f9d9dd3395a792c46c77d33c23b2b39f`
- `bramble-palette-preview.glb` blob `25293e9358b34eff5550c1d4cf3b37db92066ec1`
