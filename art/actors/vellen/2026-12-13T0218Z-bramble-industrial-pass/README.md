# V-63 Bramble — industrial pass

![V-63 Bramble industrial pass](industrial-hero.webp)

[Blender](v63-bramble.blend) · [Front](industrial-front.webp) · [Side](industrial-side.webp) · [Rear](industrial-rear.webp) · [Matched-camera before/after](same-view-comparison.webp) · [Checks](verification.json)

The owner found [the first clean-sheet attempt](https://github.com/techrote/astromecha/tree/f1487bc749554ba79c4b625b6bd56063d74b41ce/art/actors/vellen/2026-12-13T0210Z-bramble-clean-sheet) recognisable in silhouette but too cute. This pass keeps the same hero and replaces the face-like round lights, softened cheeks and clamp shell with recessed rectangular amber lamps, dark forged visors, thick clipped armor plates, visible lock fasteners and oxide hazard stripes. The drill now has a separate heavily toothed outer collar and exposed carrier hoses. The original and this revision remain editable; no game or gallery edits.

The main render is a low-angle Blender view with a small studio crop (1400 × 1000 from 1400 × 1100, no changes to model pixels). The comparison matches camera and light rig, not backdrop or material. The big shape is kept; overlapping cheek plates, physical separations and visible load paths are the actual geometry changes, not a new grade on the same render. Some secondary detail is still cleaner and more orderly than the concept. Keep the source artwork private.

Blender 4.3.2 headless reopen passed. 402 meshes, 18 curves, 9 articulated/detachable part groups and one stencil. Frame 27 changes 145 descendant transforms through eight animated groups and frame 100 returns to the exact bind pose values. The sample auger detach preserved the world transforms in the hierarchy to 2.4×10⁻⁷ model units. No physical clearance or Godot/game qualification. SHA-256 `2d4714f1b36f4adc9292a276b9ddf0dd6f1d47b8844b7a532eae2393eb24cd9f`.

| File | Git blob |
| --- | --- |
| v63-bramble.blend | `28ccfadc64280618f84aa01c48cdd6887aa98fc0` |
| build.py | `13a86e05e9fc547722c1a1e36ce3ee0bc64cb750` |
| check.py | `9ecae5d5cce5d132dd26357b7e264c3481727ff2` |
| verification.json | `3c2221794487b56674f502a7efc7856eddcd6e3c` |
| industrial-hero.webp | `8787309d97420289e856aee66aeaa63893a88160` |
| industrial-front.webp | `b70751a053f97679f772833fbe72311f91080fa9` |
| industrial-side.webp | `6f4d82452b5ed62b632c81a7cdaa40e834d4accd` |
| industrial-rear.webp | `e3ee5e404ccbbcf298005d595b55f5332a1835f3` |
| same-view-comparison.webp | `ab009fad8bc426797e671374b8fe32a36d2849f5` |
