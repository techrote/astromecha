# Bramble · Godot sampled clip custody

Exact [original colourless-donor review export](https://github.com/techrote/astromecha/commit/8e3d0569cf87f9eb15f3f487a0bf606c479966cf), GLB blob `2f95a33c37bae37a0316a91c7ab4c9c72e41b7c1`, and [fallback](https://github.com/techrote/astromecha/commit/ca9fb7a8f0f8485b67c2eaae463ebc5302784f32), blob `bf8e915209fb5b84eaad5f7c4af6a0569d33f935`. Follow on from the helper's [resource import](https://github.com/techrote/astromecha/commit/cd3a7e7b94c9adaf7a2b2fe9faba5e9ccb21249b). Godot 4.7.2 fresh isolated Compatibility import; engine animation seek emitted changing transforms for all 15 clips. 75 paired poses compare actual Transform3D values keyed by relative scene path across both instanced assets, identical against the byte-pinned unpatched control. This shows the albedo fallback has no sampled clip regression; not visual material parity, gameplay controls, contact, frame pacing or runtime release. No code or assets overwritten. Next compare matched Godot viewport views when GPU-capable rendering is available.

[Probe](sample.gd) · [receipt](sample.log). Name the pinned inputs original.glb and fallback.glb in a fresh Godot project, import and run the script headlessly.

- `sample.gd`: `88f536e510df910d60dbbd4cc85ee4d911ea589f`
- `sample.log`: `dc5becce1dfcb9c2905958360552bf48b500a4a4`
