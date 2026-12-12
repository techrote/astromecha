# Hiveframe compact blossom · review GLB

[Exact artist source](https://github.com/techrote/astromecha/blob/71e36a4e5e72ef36a46bd7cf55c9a5f766563d15/art/actors/synthara/2026-12-12T1259Z-hiveframe-compact-blossom/hiveframe-compact-flower.blend), blob `52e699e73c6b914237a1579a9aeaa673766b60aa`. A new export of the compact blossom, not the earlier full-size Hiveframe. No edits to source. Blender 4.3.2: **205 visible mesh nodes** including four former curves, exact expected/exported names, 205 reimported meshes and **22 named clips** including all seven fold hinges. [Standard export](hiveframe-compact-review.glb) preserves the unmodified baseline.

The usual five ramp-driven glTF omissions are visible in the standard export. [Material-corrected review GLB](fallback.glb) adds only source midpoint colour factors, leaving mesh, animations and BIN chunk unchanged. Matched source/standard/fallback renders: hero mean RGB error **47.14→16.15**, side **40.99→17.27**, identical before/after silhouette masks. Gold collars, teal and dark shell contrast recover; image retains unbaked wear differences. Not a clip-playback, clearance, game, or Godot acceptance claim. Next reimport this exact artifact in Godot with matched material review and inspect flower deployment and projectile-free detach fixture separately.

[Hero](hero-comparison.jpg) · [side](side-comparison.jpg) · [export audit](export-qc.json) · [patch](patch.json) · [render metrics](render-result.json). For reproduction, run [export.py](export.py) beside the exact model named src.blend, then name the same model source.blend, copy the unmodified GLB to before.glb, run [fallback.py](fallback.py) and [compare.py](compare.py).

- `fallback.glb`: `a018aba79fde1447a3b0835f5ffe843d04e0b059`
- `hiveframe-compact-review.glb`: `55dc2da5c81a748a2c537e3070aee0268e5c44d1`
- `hero-comparison.jpg`: `dbe5ce98c143e196501a438da87d81f0f916bef2`
- `side-comparison.jpg`: `8788a3755a5a277338f449d5e9cc670d9adf93e3`
- `export-qc.json`: `c17fec54273e1eea200fb3d36f9d36f35792f8ab`
- `patch.json`: `7e6df6d5e56ed66a49238f45ff8bb869990ed322`
- `render-result.json`: `cf32bfdb4183285f86f1e266ed4a98be11251289`
- `export.py`: `794940fa2dc93c71ad8050972f13acccdf3cf4cf`
- `fallback.py`: `ef7f7f8474833760d1dd1b0badf8f1f0bb2d267b`
- `compare.py`: `3d9908d98114d572fd517ea8908a90136d865933`
