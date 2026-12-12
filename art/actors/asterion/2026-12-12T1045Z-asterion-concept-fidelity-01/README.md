# AC-74 Pathfinder · concept-fidelity corrective pass 01

**Editable exterior review, not a replacement runtime asset.** Directly reviewed the private faction design sheet’s orthographic and hero references. Only original model geometry and renders are published; the concept sheet is not copied here. The [prior editable rig](https://github.com/techrote/astromecha/blob/4926e65eed99290d758e4f47fd9d97627887cfd9/art/actors/asterion/2026-12-12T0739Z-ac74-pathfinder/pathfinder.blend), blob `6b8d8f3bb3ea552b98a3301ec89c8a3c19bedf53`, remains intact.

The cockpit now has a steep blue canopy in a yellow cage, an ivory shoulder panel, independent teal optical blocks and a narrow burgundy pennant; the open aft ring gains discrete gold yokes on the original detachable segments.

**Visual review:** The paired view uses the same camera, orthographic extent and lighting in both frames, original left and rebody right. The front and side PNGs are deliberate review views, not inferred images or authoritative blueprint dimensions. Some old exterior pieces are hidden in the rebody so the source cleanup remains reversible. Spacecraft stays legless.

**Rig preservation:** Blender 4.3.2 reopened the editable source and draft; exact world matrices for 183 original actor nodes across five frames and 13 original action curves matched. Draft visible mesh nodes 292 vs 160 original; no claims about runtime draw calls, no packaged GLB yet. New visual ownership is grouped atop the original rig, but animation collision, complete detach, visual LOD, texture bake, Godot and gameplay remain unqualified.

**Next:** Verify a side-view ring radius/cab ratio, then rerun the arc-release envelope against the new lamp/dressing and pivots. Do not use this pass as clearance evidence.

Generate from the prior file with Blender headless using `a_stage.py` then `render_fixed.py -- asterion`; use `custody.py` for original and new file. Artists should start from the concept sheet and this visual review, not treat the earlier helper benches as aesthetic acceptance. Match front/side masses, canopy, engines and asymmetric equipment before making another performance-only pass.

- [asterion-fidelity.blend](asterion-fidelity.blend) · Git blob `60f0384baf18b86dc44424ee8f84776dedbc201a`
- [asterion-comparison.jpg](asterion-comparison.jpg) · Git blob `6e581cd94b5a036d503156d95902df98448d9b06`
- [asterion-review-front.png](asterion-review-front.png) · Git blob `dd139f3227fc1a2a578b3375ce0dff249fea2229`
- [asterion-review-side.png](asterion-review-side.png) · Git blob `9aac67e6e2c7658f9d3020c0ef1ea4fa61579579`
- [asterion-review-hero.png](asterion-review-hero.png) · Git blob `7e5179dc8d1e897e1c145d2e6f1fdfccd11821a8`
