# Bramble · Godot materializes rest tracks on import

Exact [fallback GLB](https://github.com/techrote/astromecha/commit/ca9fb7a8f0f8485b67c2eaae463ebc5302784f32), blob `bf8e915209fb5b84eaad5f7c4af6a0569d33f935`, following [independent ownership audit](https://github.com/techrote/astromecha/commit/e6163a26bb209592b47965fc0f46fa80da6385b4). **The export was already sparse.** Parsing raw GLB showed one rotation channel per clip; the attempted constant-key prune produced the exact same Git blob. Godot 4.7.2 Compatibility standalone import creates the other rest keys even with `animation/remove_immutable_tracks=true` in this fixture. No export or game files changed.

A scratch post-import probe removes a track only when all keys equal the target's neutral quaternion within 1e−6 component tolerance, treating antipodal signs as the same rotation. Removes 210 tracks. Across all 15 clips and five fresh-neutral samples each, **75/75** match exactly on 306 local transforms. Unfiltered hatch seek resets a previously posed drill; after pruning the same sequence leaves drill transform exactly preserved. This is a two-action sequential witness and an import-layer candidate, not a production Godot change or arbitrary overlapping blast/part animation support. Next check constrained groups and settle an explicit reset policy when commands stop.

[Raw GLB check](sparse.py) · [channel receipt](glb.json) · [unfiltered control](verify.gd) / [log](probe.log) · [scratch prune](prune.gd) / [log](prune.log). To reproduce, load the same unmodified GLB under original.glb and fallback.glb in a fresh testing project and run verify/prune headlessly.

- `sparse.py`: `c680a62167bd7736e93a798f341c09790e4a012c`
- `glb.json`: `9eec878f414987feadbd301a8121bfe0fe134fcf`
- `verify.gd`: `6d012716110a3c3d9db4db08080b12b17ac0c20a`
- `probe.log`: `c751c6ad670ccb9e43505b6593b84fb9c5aa8c4d`
- `prune.gd`: `cd20fe4723b24f1c3279539543985393ea6f6c1b`
- `prune.log`: `852b0e464b2d09750bf211443a4a086b0028d6a5`
