# Mycelion MC-9 Covenant

**Draft/HOLD** · [Blender actor](covenant.blend) · [Godot-imported GLB](covenant.glb) · [alternate survey satellite](satellite.glb) · [inspection sheet](inspection.jpg) · [hero](hero.png) · [exploded](breakout.png). Original game art following the [Mycelion packet](https://github.com/techrote/astromecha/commit/f6f71feb2be8d614835bf8c31c273e1a9e6a14a0); no source image bytes, no gameplay code or main change.

Angular carbon cluster pods, bone-white and dulled teal tesserae, orange sensor gaps, no legs. Four independently tilting breakaway clusters, two shell petals, two gimballed nozzle assemblies and one removable sliding exchange pod. Independent manipulator shoulder/elbow/wrist and grasp, hatch and sensor. Nine named detachable groups instead of an individual rigid body per nodule. Stripped pressure spine retains real closed bone shells, socket plugs and externally visible conduit. The spare survey satellite seats on the exchange socket, not a duplicate actor. Measured authored input: 183 objects, 153 meshes, 2,950 source faces pre-modifier. Proxy suggestions only; gameplay loads/COM and real contact not assigned.

**Verified:** native Blender 4.3.2 reopen with no linked libraries; closed source polygon edge incidence, bounded RGBA views, eight plus exchange detach roots, static swap and articulated detach pose setup. Godot 4.7.2 headless imported both GLBs and checked 153 visual meshes, 18 retained actions, `Mount_Exchange` at −1.47 m forward in Godot and exact alternate seating. Activated an actual imported cluster trim action, detached its parent and checked the animated child's global transform was retained. Blender +Y forward/+Z up, Godot −Z/+Y. Frame 1 neutral, f31 action, f61 return; proof sheet shows neutral, active rear, front/side, alternate, breakout and capped core. Exploded and stripped views are offline proof only.

[Part manifest](asset.json) · [Source generator](covenant.py) · [SHA-256](SHA256SUMS) · [Godot verifier](import-test/verify.gd) and [result](import-test/results.txt). Copy both GLBs into import-test before running `godot --headless --path import-test --script verify.gd`. Continuous clearance, game breakups, final GPU appearance, performance and deployed satellite simulation were not tested. Next polish shell breakup edges and compare occupied tool/cluster envelopes over the full motion range without altering the original branch output.

- covenant.blend: `c4b892f381e51b4cbbd5968bde0155ba008f2dbb`
- covenant.glb: `272de4f13d7353fa68d591b8048f3db06efb1807`
- satellite.glb: `a7daf35bb4bfff9a820f04f456f0bc625cdc4e0a`
- inspection.jpg: `b0fa9b063ee2894264d2c6950be54f19021bac00`
- hero.png: `c5977d4b0b6087624dba94f085ec04952f356d50`
- breakout.png: `3bdc73de8706eee5dfabd728bb430c53e141848c`
