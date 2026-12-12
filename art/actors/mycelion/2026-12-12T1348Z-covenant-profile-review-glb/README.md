# MC-9 Covenant: profile review GLB

[Exact revised source](https://github.com/techrote/astromecha/commit/f88ff5e9f90145e91a9f78ba78e50a533e894d93) Blender blob `f5824e430117f71972570888ab98d28ddfdb3de3`. Source unchanged. Standard export and Blender reopen contain 252 meshes including two exported curves, with exact expected/exported mesh-name sets and 18 exported named actions. [Export QC](export-qc.json). [Unmodified standard GLB](covenant-profile-review.glb) and [review fallback](fallback.glb).

The exporter omitted the ramp-driven base colour on seven materials. The fallback supplies the midpoint of each source ramp as a linear glTF factor without altering any mesh, scene, animation, buffer or binary chunk. Matched hero/side 12-sample Blender Cycles comparisons, source/standard/fallback: RGB mean error **35.12→9.88** and **28.48→9.93** on common silhouette; before/after silhouettes exactly equal. [Hero](hero-comparison.jpg) · [side](side-comparison.jpg) · [metrics](render-result.json) · [patch receipt](patch.json). Wear remains approximated, not baked; no Godot scene, full new rail movement sweep, collision or engine acceptance.

Recipes: `blender -b src.blend -P export.py`; copy that exact source to `source.blend` and the standard export to `before.glb`, then `blender -b source.blend -P fallback.py`; run `python compare.py`.

- `covenant-profile-review.glb`: `446b851c9bb9890f6009dbba97cd8e970096ba86`
- `fallback.glb`: `1e2deb6a99cf8482325206f2d9eb19ce6b33f325`
- `export.py`: `a44508e6d7e9bc0f3303d6452c5478695771caba`
- `fallback.py`: `5fbaccc23024755146a09713e61bab7a7436b924`
- `compare.py`: `3d9908d98114d572fd517ea8908a90136d865933`
- `hero-comparison.jpg`: `a813b86c6431fe0a3481ae3f1030f938ba169562`
- `side-comparison.jpg`: `39e5b99106834deb3b709e4de2db0253ba8b429e`
- `export-qc.json`: `6543c73574c913a684d882316d883fe641e084ff`
- `patch.json`: `6c3b8de252129afc0e6f8573b11f55c43e037409`
- `render-result.json`: `9e096408f06deb552533ff8cfc5bbc6e65f27437`
