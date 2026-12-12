# MC-9 Covenant · concept-fidelity corrective pass 01

**Editable exterior review, not a replacement runtime asset.** Directly reviewed the private faction design sheet’s orthographic and hero references. Only original model geometry and renders are published; the concept sheet is not copied here. The [prior editable rig](https://github.com/techrote/astromecha/blob/e1a0095ac4978d220fde4253da86ac5118db0154/art/actors/mycelion/2026-12-12T0948Z-covenant-two-clusters/covenant-two-clusters.blend), blob `c68d0855dacd068b2dffb2f426feebfa6566f8e4`, remains intact.

The silhouette is reorganized around a deep amber central optic, sharply raked ceramic cheeks, two differently oriented large teal shoulder plates, narrow black nodular skeleton and angular vents and lower fins. Some prior coin-like ornament is hidden, not deleted.

**Visual review:** The paired view uses the same camera, orthographic extent and lighting in both frames, original left and rebody right. The front and side PNGs are deliberate review views, not inferred images or authoritative blueprint dimensions. Some old exterior pieces are hidden in the rebody so the source cleanup remains reversible. Spacecraft stays legless.

**Rig preservation:** Blender 4.3.2 reopened the editable source and draft; exact world matrices for 167 original actor nodes across five frames and 18 original action curves matched. Draft visible mesh nodes 236 vs 137 original; no claims about runtime draw calls, no packaged GLB yet. New visual ownership is grouped atop the original rig, but animation collision, complete detach, visual LOD, texture bake, Godot and gameplay remain unqualified.

**Next:** Trim oversized teal shoulder plates toward the sheet, grow the asymmetrical front salvage rail and do a full camera/detach clearance pass before rebatching add-ons.

Generate from the prior file with Blender headless using `m_stage.py` then `render_fixed.py -- mycelion`; use `custody.py` for original and new file. Artists should start from the concept sheet and this visual review, not treat the earlier helper benches as aesthetic acceptance. Match front/side masses, canopy, engines and asymmetric equipment before making another performance-only pass.

- [mycelion-fidelity.blend](mycelion-fidelity.blend) · Git blob `23157a2f2ee71006fe12265d293e0680dbf33aee`
- [mycelion-comparison.jpg](mycelion-comparison.jpg) · Git blob `9bf18d814cbda332b315ab16fbf01ad160c9bdd4`
- [mycelion-review-front.png](mycelion-review-front.png) · Git blob `579a4900f358162d5769e3895942125b97b80aaf`
- [mycelion-review-side.png](mycelion-review-side.png) · Git blob `b93bcbfbcb2073dffa32cf248af9d226a4a82c0f`
- [mycelion-review-hero.png](mycelion-review-hero.png) · Git blob `ecee5e97d2ac824d8cab6945091913c4536eb7c0`
