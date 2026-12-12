# Bramble · independent Godot material import

Exact [artist fallback export](https://github.com/techrote/astromecha/commit/ca9fb7a8f0f8485b67c2eaae463ebc5302784f32), Git blob `bf8e915209fb5b84eaad5f7c4af6a0569d33f935`. Godot 4.7.2 headless Compatibility in an isolated project. The imported scene instantiated 279 mesh nodes, 279 surfaces and 15 named clips. All 14 sampled StandardMaterial3D albedos were non-white, including Burnt warning paint `c16324ff` and Gunmetal `55656fff`. This verifies carry-through of colour and clips at resource load, not a Godot screen render, animation playback or final material/faction art admission.

[Probe](probe.gd) · [engine output](probe.log). Reproduce in a fresh project: copy the exact GLB as `bramble.glb`, copy `probe.gd`, run `godot --headless --editor --import` then `godot --headless --script res://probe.gd`. Next compare a Godot rendered hero/side witness using the same view and lighting; examine residual wear and F0 without changing donor geometry.

- `probe.gd`: `1e2c374e0a2c0e36455c48563911a1336421b1ef`
- `probe.log`: `0898617c65fe43de373d32ffb55704c02af7a131`
