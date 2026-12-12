# Covenant · independent Godot import of colour fallback

Pinned [artist GLB candidate](https://github.com/techrote/astromecha/commit/8990ca57b8ac2462687bb90898b1d6d426ebe5bb), exact fallback blob `1e2deb6a99cf8482325206f2d9eb19ce6b33f325`. Godot 4.7.2 Compatibility fresh headless project. Import and separate scene instantiation show 252 mesh nodes/surfaces, 18 named clips, and 16 non-white material albedos. Mineral plate 1 `cdc8b3ff`, deep enamel `3f7b79ff`, and teal nodules `34847aff` survive. This confirms the resource colours and clip inventory, not viewport appearance or acceptable articulation/detach behaviour. Next compare lit camera pairs in Godot and exercise actual clip playback.

[Probe](probe.gd) · [output](probe.log). Reproduce by copying the exact fallback GLB as `bramble.glb` to an empty Godot project (the reused probe uses that local test filename), importing headlessly, and running `godot --headless --script res://probe.gd`. No changes to artist, runtime or game sources.

- `probe.gd`: `1e2c374e0a2c0e36455c48563911a1336421b1ef`
- `probe.log`: `1cbe74faa268b22837dbea90abcf0acf1394fb6e`