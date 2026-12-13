# V-63 Bramble — clean-sheet extraction frame

![Bramble hero, front three-quarter](bramble-hero.webp)

[Editable Blender](v63-bramble.blend) · [Front](bramble-front.webp) · [Side](bramble-side.webp) · [Rear three-quarter](bramble-rear.webp) · [Verification](verification.json)

**Original review model, not game-ready.** Built directly from an empty Blender file using the supplied concept for visual direction. No prior Bramble mesh, materials, rig, generator or image pixels were imported. This is one legless hero in an extraction configuration: the sheet's squat pressure cab, high work lights, chalk hazard cheeks, slate steel, ochre grab rails and tightly clustered underslung engine bells, paired with a port auger and starboard grapple. The tools are asymmetric by design. The full-resolution frames are Blender renders, not repaints of the sheet. The private artwork is not redistributed.

- **Art choices:** Broken-up armor layers sit over dark cast structure. Burnished joints, bolt seats, protected hoses and porcelain engine throats are built geometry; steel and chalk wear use procedural Blender materials. The bronze-tinted pane has restrained reflection but is still lighter than the reference at the hero angle. Treatment remains more simplified and regular than the source, notably the rear cassettes and fine grime.
- **Editable:** Blender 4.3.2, +Z up, -Y forward, authored units as provisional metres. Select the vehicle root separately from the studio rig. Nine named nested part groups; eight have a modest review sweep on frames 1–100. Three underside engine units, shoulder/elbow assemblies and the two tool interfaces remain separately editable. Socket hardware and light spill are not joined to the model.
- **Verified against the delivered Blend:** Headless reopen; no external images; 341 mesh objects, 16 curves, one type object and nine child empties. 7,348 original mesh vertices and 5,507 original faces before modifiers. Frame 27 moved 118 model object transforms; frame 100 returned exactly to the frame-1 transforms. One auger separation at the review pose retained descendant world transforms within 2.4×10⁻⁷ model units.
- **Not qualified:** Full joint-range interference, collision, damage integration, actual gameplay, materials outside Blender and equivalence to the concept. No GLB is offered as a material-equivalent port. No main, gallery or previous art changes.

To regenerate this independent study: `blender -b -t 12 -P build.py` from a writable directory; use `OUT_DIR` to redirect output or `RENDER=0` to build the scene without rendering. Verify the resulting model with `blender -b v63-bramble.blend -P check.py`. The renderer is CPU Cycles; review images in this branch are WebP derivatives of the Blender PNGs.

Editable asset SHA-256: `878b01c05562a29d6f447e443b39ff5399b9a10f402a795484d2944035c6de18`.

| File | Git blob |
| --- | --- |
| v63-bramble.blend | `1eacd3a1512421e5a80e5478817a601b51ee56fb` |
| build.py | `b2eccf261d2533a3f64f0aeabc54c94cb3ed3711` |
| check.py | `9ecae5d5cce5d132dd26357b7e264c3481727ff2` |
| verification.json | `c18785bd58e1e0be992097c93c6bfc333f71b840` |
| bramble-hero.webp | `6b722094d8bd78ac1033b12a615b6c308ca12671` |
| bramble-front.webp | `0eec901f3af047492a6dc0a7b17340e5a0f8a382` |
| bramble-side.webp | `1170638cb37c4d021426f5c74c0c03aa6b7fb5b1` |
| bramble-rear.webp | `f20b03892704f79ba74091aefb7d7669776f4681` |
