# Metal breccia · fracture boundary audit

**Keep face UV as the default.** On a fixed cut edge, object-space triplanar blended away some albedo jumps, but it did not clean up the phase-only boundary enough to justify enabling it across the entire rock. The deliberate contrast of the newly cut material is not a defect.

Source: [exact artist package and map manifest](https://github.com/techrote/astromecha/tree/905dfc86ccd18ecbb62e86c4a36f03a7de4b47e1/art/environment/asteroid-materials-20261213/02-metal-breccia). Same 38-triangle uncut and 54-triangle split fixtures with a 14-triangle cap. Blender XYZ scale 1.5 units per repeat; no geometry change. Use the identical source maps; no optional micro layer. [Earlier carbon seam audit](https://github.com/techrote/astromecha/tree/4ff7f567845d610433119f4e0ea793d79345d124/art/environment/asteroid-material-render-checks-20261213/01-carbon-uv-controls) identified phase seams but processed no GPU frames.

[Measured albedo model](seam-model.json) | [Visual evidence chart](edge-step-proof.jpg) | [Headless engine check](godot-result.txt) | [Display failure](display-attempt.txt)

| Split rock boundary case, 240 samples | Face UV p95 | 3-axis weighted p95 |
|---|---:|---:|
| Same albedo both sides (UV phase only) | 37.68 | 36.59 |
| Authored cap and exterior albedos | 40.72 | 34.86 |
| Same authored surface outside fracture boundary (975 samples) | 21.10 | 13.60 |

Values are mean absolute RGB8 channel differences per sample, then p95 over the sample set. Each 3-axis value is a nearest-texel weighted sum of all three planes on each face, weights proportional to squared absolute face normals. The same 15 interior edge samples per pair are used for both controls. This model is not the Godot shader: no tint/linearization, directional sign behavior, tangent-normal correction, roughness or interpolation contribution is measured. Flat normal changes at hard geometric edges can still change weights and texture phase. Do not infer visibility or timing from these numbers.

For reproduction, copy the exact artist fixture and four stock maps plus the artist map manifest beside this README. Run `python seam_model.py` (NumPy/Pillow), then `godot --headless --path godot -- --verify` (Godot 4.7.2 checked). The fixture and stock materials passed headless; actual captures were unavailable in this compute environment (both X11 and Wayland absent). With a display, `godot --path godot` captures matched left and right lights, grazing and flight scales in both modes. Static frames still will not establish shimmer: rerun the same camera/light motion on the actual target first.

**Next single correction to test:** choose a shared planar UV basis just for the cut cap and its one-ring transition, keeping the full fresh material on the cap. Compare against this optional triplanar reference before adoption. No mandatory shader or more polygon detail.
