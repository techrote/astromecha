# Hiveframe · paired Godot colour custody

Pinned [artist exports](https://github.com/techrote/astromecha/commit/8766fb9a569a83b080efbf8aeb25e8c0c13c2819): original compact GLB blob `55dc2da5c81a748a2c537e3070aee0268e5c44d1`, fallback blob `a018aba79fde1447a3b0835f5ffe843d04e0b059`. Fresh Godot 4.7.2 Compatibility headless import. Both scenes instantiate 205 meshes, 205 surfaces and the same 22 named clips. Exactly five named albedo defaults move from pure white to authored fallback colours; 11 other material defaults remain unchanged. For example, patinated enamel becomes `3f7b79ff`, oily gunmetal `3a4146ff`. This verifies resource import, not viewport matching, baked wear, detachment or animation playback. No artist or runtime files changed. Next render both Godot views against the artist camera or run a pose sample.

[Probe](probe.gd) · [paired receipt](paired.log). Reproduce with the pinned files called `original.glb` and `fallback.glb` in an isolated Godot project: import headless and run `godot --headless --script res://probe.gd`.

- `probe.gd`: `1fee343b06ffe60769b0fc762f18109d29ff863e`
- `paired.log`: `810b6f80a351cf3938ec9e6fc8ea85eda77cd6bb`
