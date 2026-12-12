# Vellen V-63 Bramble · articulated salvage actor

**Draft/HOLD** · [Editable Blender rig](bramble.blend) · [Godot-imported actor GLB](bramble.glb) · [separate scoop GLB](scoop.glb) · [seven-view proof](inspection.jpg) · [hero RGBA](hero.png) · [exploded RGBA](exploded.png). Original art study from private owner concept and [Vellen build brief](https://github.com/techrote/astromecha/commit/a3ed2253cb11180c7fe92c1dc9ef8bf6b988a0ad), no source picture bytes included. No change to game/main.

Legless amber pressure cab; serviceable orange side plates; actual hollow annular thruster bells; wide rail and two arms with separate shoulder/elbow/wrist; rotating bit, independent grab fingers, hatch and sensor. Eight explicit detachable roots. Capped pressure cage and socket lands remain visible after removing payloads, cheeks, arms and bells. Spare scoop replaces the left drill on the same mount. No mass data or configured game collision. Motor/nozzle/thruster shapes are fictional game art.

Metres, Blender +Y forward/+Z up; GLB/Godot −Z forward/+Y up. Neutral at f1, active angles/hatch open at f36 and neutral at f72. GLB 15 independent short transform actions (not a runtime action mixer). Inspection sheet shows neutral oblique, rear operation, front, side, scoop swap, exploded and stripped core. Exploded and stripped are generated QA states, not embedded breakup scenes. Native source has 145 actor objects/118 visual meshes and 1,612 source faces before modifiers; all source mesh edges have two incident polygons. That is a topological check, not a claim of mechanically nonoverlapping parts.

**Verified:** Blender 4.3.2 clean native reopen, eight detachment roots, no external libraries, tool matrix survived detached reparent at an articulated pose, spare mount was identical in neutral proof. Godot 4.7.2 headless loaded both exact GLBs, verified 118 instantiated meshes and 15 actions, −2.03 m neutral left mount, activated imported shoulder animation, preserved tool world pose on reparent and matched spare world transform. [Reproduce](import-test/verify.gd): copy both GLBs into import-test, then `godot --headless --path import-test --script verify.gd`. [Test result](import-test/results.txt), [generator](bramble.py), [part manifest](asset.json), [SHA-256](SHA256SUMS).

Frames/part ordering checked visually, not continuous interference, real collision, force, visibility-controller behavior, GPU, gameplay or large-batch performance. Next improve underside/cab surface weathering and run bounded kinematic sweep; the art is not a finished in-game actor.

- bramble.blend: `ab002dce489a837219db5542b985941d5813f58b`
- bramble.glb: `3f0e9b2d1c0b9fde7e54796be2f8bb3ea0e8c45c`
- scoop.glb: `c48d16a4eb2235626c61ccf8e18cbed7e567c2ee`
- inspection.jpg: `6c7574bc00a263e609b4135d40858e3ea137ab11`
- hero.png: `63fc793b732cfe122bd54e12f52f2917074a10a1`
- exploded.png: `8d0dd5d9b54eb37d87f142fec2475e0809d99d30`
