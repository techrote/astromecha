# V-63 Bramble · corrected body export
Review only. The [exact owner-directed exterior](https://github.com/techrote/astromecha/commit/fcf070446aab0722cd5fa4d055b121d45ae9e889), source blob `d77a4ba714d1b2efc0cf3e55cad11c52314bb285`, is unchanged. This is not the pre-rebody GLB or a change to the game.

The export selects visible ActorRoot descendants, excludes hidden donor skin (including the old amber aperture divider), and converts visible spline trims in the export session only. Blender 4.3.2 checked the exact expected/exported node name set. Godot 4.7.2 generated the scene with 279 mesh instances and 15 imported animation clips, including independent nozzle yaw/pitch, two jaw tracks, hatch and work sensor. [Named source/export audit](export-audit.json). [Standalone import log](godot.log).

[GLB review](bramble-review.glb), 700,196 bytes, SHA-256 `80387ec8c36067006d1f0bf492104969293149605b1a829c00f2452af1989878`. Reproduce beside the exact source using `blender -b source.blend -t 2 -P export_review.py`; then `godot --headless --path . --script review.gd` with this fixture. Mesh and clip counts do not qualify material parity, playback envelopes or complete disassembly; same-light export visual parity is the next gate.

Output Git blobs:
- `bramble-review.glb`: `2f95a33c37bae37a0316a91c7ab4c9c72e41b7c1`
- `export_review.py`: `a0ce6fdf59888cb8609daacf8d621b3c359afe70`
- `export-audit.json`: `715334822e84eec35d8843091e45f6271e8b1e61`
- `project.godot`: `bad054c96f013035f601cf7c63ff5359433f953e`
- `review.gd`: `917c1413863a3b5031ab6b2c0996edabdfc720d0`
- `godot.log`: `bc1348c0ec61a39ef8d8c0c67f7742b8cbb9c61f`
