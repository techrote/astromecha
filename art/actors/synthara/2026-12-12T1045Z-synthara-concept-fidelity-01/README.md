# MYR-9 Hiveframe · concept-fidelity corrective pass 01

**Editable exterior review, not a replacement runtime asset.** Directly reviewed the private faction design sheet’s orthographic and hero references. Only original model geometry and renders are published; the concept sheet is not copied here. The [prior editable rig](https://github.com/techrote/astromecha/blob/a4fd802cd93fa0d49130658b53082542fdb03190/art/actors/synthara/2026-12-12T0759Z-myr9-hiveframe/hiveframe.blend), blob `d24f9e89973c188e5c6f6cd8b5270a8d475bd5ba`, remains intact.

The round teal bubble is replaced by a dark violet angular canopy, separated bolted ivory-and-teal carapace, sleeve below the existing dorsal flower and visible violet growth struts. The original oversize rear disc is hidden on this variant and replaced by a short capped coupling behind a new central downward bell.

**Visual review:** The paired view uses the same camera, orthographic extent and lighting in both frames, original left and rebody right. The front and side PNGs are deliberate review views, not inferred images or authoritative blueprint dimensions. Some old exterior pieces are hidden in the rebody so the source cleanup remains reversible. Spacecraft stays legless.

**Rig preservation:** Blender 4.3.2 reopened the editable source and draft; exact world matrices for 179 original actor nodes across five frames and 22 original action curves matched. Draft visible mesh nodes 201 vs 141 original; no claims about runtime draw calls, no packaged GLB yet. New visual ownership is grouped atop the original rig, but animation collision, complete detach, visual LOD, texture bake, Godot and gameplay remain unqualified.

**Next:** The concept still has a denser bow, smaller blossom and more compact shoulder-to-canopy transition. Refit those and re-verify the parked-flower service envelope with the new armor.

Generate from the prior file with Blender headless using `s_stage.py` then `render_fixed.py -- synthara`; use `custody.py` for original and new file. Artists should start from the concept sheet and this visual review, not treat the earlier helper benches as aesthetic acceptance. Match front/side masses, canopy, engines and asymmetric equipment before making another performance-only pass.

- [synthara-fidelity.blend](synthara-fidelity.blend) · Git blob `a34155962f348759888c797d2fe375ab7ed9451d`
- [synthara-comparison.jpg](synthara-comparison.jpg) · Git blob `b867d739983b2cabcbd8f5b4370a0f05fad6aebb`
- [synthara-review-front.png](synthara-review-front.png) · Git blob `19aa9358680ee2ef501ff43a4822713543c05723`
- [synthara-review-side.png](synthara-review-side.png) · Git blob `acf3270eea06765b20ce0231958348b0510f4b51`
- [synthara-review-hero.png](synthara-review-hero.png) · Git blob `4bef8d8ef66eff8157de3f94179cfab6213d9f30`
