# Asterion AC-74 Pathfinder

**Draft/HOLD** · [Editable Blender actor](pathfinder.blend) · [Godot-imported actor](pathfinder.glb) · [separate survey retort](retort.glb) · [seven-view proof](inspection.jpg) · [hero RGBA](hero.png) · [ring breakup RGBA](breakout.png). Original interpretation of the private owner concept and [build brief](https://github.com/techrote/astromecha/commit/2f81c877d011695b4add61600e9cd410208a07ba); no concept bytes redistributed, no game/main changed.

Frontier coring craft: long ivory pressure spine, teal visor, open ochre trusses, four capped rear ring quarters on a slow tilting carrier. Separate thrust rack and gimballed bell axes. Two clasp fingers, shoulder/elbow/wrist, cap hatch, yaw sensor and drill-spin rig. Retort cartridge fits the same socket without replacing the spine. Seven stable detach roots for the quarters, thrust rack, manipulator and coring cartridge; eight closed rear cap studs plus bus shell read after breakup. Whole ring is never a flat disk. Compound proxies are suggestions, not implemented engine collision. No actual mass or break loads specified.

Metres, Blender +Y forward/+Z up to GLB/Godot −Z/+Y. Neutral f1, operation f37, f73 neutral. Pack keeps 13 independently selectable transform actions, 183 actor objects/160 meshes and 3,262 source faces before bevel. Source geometry edge incidence checked for closed shells. Reopened exact .blend, no linked libraries. Blender matrix checks preserved ring sector position before deliberate proof displacement; all proof frames have bounded RGBA. Proof views are offline editorial states, not a built-in breakup controller. No continuous joint sweep, dynamics, GPU or gameplay run.

Godot 4.7.2 headless imported both GLBs and verified 160 meshes, 13 actions, independent rack and four ring roots, the −1.26 m forward socket, actuated carrier tilt and world-transform-preserving reparent of a ring sector at that pose. Retort fit verified at the true imported mount. [Manifest](asset.json) · [checksum list](SHA256SUMS) · [source](pathfinder.py) · [Godot check](import-test/verify.gd) and [run output](import-test/results.txt). For retesting, copy both GLBs into import-test, then `godot --headless --path import-test --script verify.gd`. Next polish worn panels and validate continuous ring/rack and hatch clearances before in-game use.

- pathfinder.blend: `6b8d8f3bb3ea552b98a3301ec89c8a3c19bedf53`
- pathfinder.glb: `777180936297807f43be454b7bb5dddec234b911`
- retort.glb: `ae585bd3672b6c479174930ae47958d88173a2bb`
- inspection.jpg: `ab5281ee946fcb28e7b7a4b5b8d906566d5cc0cc`
- hero.png: `60ad9fa179d593e010ba3cbe176956c8004121a0`
- breakout.png: `946d7dbe2e9fddfc5944d0e475507f877d26c135`
