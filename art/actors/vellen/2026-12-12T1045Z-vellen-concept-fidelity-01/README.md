# V-63 Bramble · concept-fidelity corrective pass 01

**Editable exterior review, not a replacement runtime asset.** Directly reviewed the private faction design sheet’s orthographic and hero references. Only original model geometry and renders are published; the concept sheet is not copied here. The [prior editable rig](https://github.com/techrote/astromecha/blob/f7666ec958d64fcac5ba06bbf30b73a7c50c4403/art/actors/vellen/2026-12-12T0733Z-v63-bramble/bramble.blend), blob `ab002dce489a837219db5542b985941d5813f58b`, remains intact.

A tall single amber-smoke canopy, dark slate pressure housing, protruding ivory repair cheeks, paired high four-cell service lamps and twin lower bell mouths replace the two-pane cab silhouette. Segmented arm guards and tool casing remain attached to their existing moving chains.

**Visual review:** The paired view uses the same camera, orthographic extent and lighting in both frames, original left and rebody right. The front and side PNGs are deliberate review views, not inferred images or authoritative blueprint dimensions. Some old exterior pieces are hidden in the rebody so the source cleanup remains reversible. Spacecraft stays legless.

**Rig preservation:** Blender 4.3.2 reopened the editable source and draft; exact world matrices for 145 original actor nodes across five frames and 15 original action curves matched. Draft visible mesh nodes 275 vs 118 original; no claims about runtime draw calls, no packaged GLB yet. New visual ownership is grouped atop the original rig, but animation collision, complete detach, visual LOD, texture bake, Godot and gameplay remain unqualified.

**Next:** The side pods and terminal shapes still need a second pass against front and rear reference; socket service clearance belongs to the earlier separate tool fixture.

Generate from the prior file with Blender headless using `v_stage.py` then `render_fixed.py -- vellen`; use `custody.py` for original and new file. Artists should start from the concept sheet and this visual review, not treat the earlier helper benches as aesthetic acceptance. Match front/side masses, canopy, engines and asymmetric equipment before making another performance-only pass.

- [vellen-fidelity.blend](vellen-fidelity.blend) · Git blob `d77a4ba714d1b2efc0cf3e55cad11c52314bb285`
- [vellen-comparison.jpg](vellen-comparison.jpg) · Git blob `8ee1a9d0d1d8a455d49702fc469d03a4b11181b2`
- [vellen-review-front.png](vellen-review-front.png) · Git blob `96197f6ce9510998f645ae79d3d596e36d01b3eb`
- [vellen-review-side.png](vellen-review-side.png) · Git blob `7637fa505003f5123d6794cd55a6d5ff2cf95d90`
- [vellen-review-hero.png](vellen-review-hero.png) · Git blob `4306a9686f1ddc1bbe439eed1c696ed334f3f50a`
