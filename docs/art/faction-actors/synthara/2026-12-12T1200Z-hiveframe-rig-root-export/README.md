# MYR-9 Hiveframe: rig-root export scope

**Review only. Corrective geometry passes import; material appearance does not.** Exact [Synthara rebody](https://github.com/techrote/astromecha/blob/0b601f47b815d07645c365a90738094cdba89497/art/actors/synthara/2026-12-12T1045Z-synthara-concept-fidelity-01/synthara-fidelity.blend), Git blob `a34155962f348759888c797d2fe375ab7ed9451d`; Blender 4.3.2 and Godot 4.7.2.

The [11:28 check](https://github.com/techrote/astromecha/commit/ade9b306f86afee2665a73b8ca7cf0b96a6fa307) correctly removed hidden predecessors, but scoped expected meshes to the old collection. Traversing `ActorRoot` independently shows that filter missed **109** intended visible parts: 105 corrective meshes and four beveled splines. The export path selects the visible rig descendants and their pivots, baking those four splines to meshes in memory without changing parent or world transform. Authoring .blend untouched. No alternate cassette, review cameras or scene lights in the GLB.

Godot instantiates **205 meshes and 22 clips**. Independently named positive witnesses include the angular cockpit brow, belly-bell throat and collar, all three rear coupling packs and both sides of the amethyst growth cluster. Legacy bell skin and 48 other hidden mesh nodes are absent; its useful pitch/yaw animation targets remain. See [manifest with allowlist](manifest.json) and [actual Godot output](godot.log).

Matched neutral-frame Blender reimport, 640×480 RGBA: [front source](front-source.png) / [import](front-import.png) mask IoU **0.971**; [side source](side-source.png) / [import](side-import.png) **0.991** (alpha >16). Colour is visibly wrong on imported procedural trim: gold wraps and other details flatten or desaturate. Shared silhouette RGB difference averages 48.46 and 40.87 channel values respectively. Hold for a material-look pass with intentional baked colours/roughness; this is not a render- or motion-equivalent production GLB. Re-run parked-flower and cassette sweep on the corrected asset after the material pass; full animation sampling and dynamics are not approved.

[Geometry review GLB](hiveframe-root-review.glb) · [export reproduction](root_export.py) · [visual check](visual.py) · [import](review.gd) · [metrics](visual.json).

- hiveframe-root-review.glb · blob `68dc7ccd57e082194cceca393aa28cac34f83f54`
- front-source.png · blob `6e0f0342840eb9fa046796bac3b2eddeef8412d8`
- front-import.png · blob `426550180eefc16a04d053f5a1fc0c5cd049a2aa`
- side-source.png · blob `81797d7b9ed2f5b51faf19f615a17d1b07106c59`
- side-import.png · blob `5dfb7e91270a18bed3e35fc73b07d829d4a6ae47`
