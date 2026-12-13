# V-63 Bramble / EX63 — blank-scene extraction frame

![Low extraction view](hero.webp)

[Native Blender](Bramble-EX63.blend) · [Front](front.webp) · [Side](side.webp) · [Rear](rear.webp) · [Early silhouette gate](silhouette-check.webp) · [Post-build verification](review.json)

Independent restart from a factory-empty Blender scene. Design source was the owner's private concept sheet, inspected visually but not included or used as image texture. No mesh, rig, material, or generator was imported from either previous Bramble study. One vehicle, shown with a heavy mining head and a shorter opposing crusher claw. No gallery replacement or game integration.

## From silhouette to structure

The front, side and low three-quarter blockout was reviewed before the finishing pass. The core is an eight-sided torsion hull built from section rings rather than separate stacked body boxes. It carries a steep, narrow pressure canopy, two thick clipped cheek slabs, a through-girder for the outside arms and three distinct load-bearing engine bells. The extraction tool extends beyond the short opposite arm and is separated on its own hardpoint. Carry the asymmetry through rear cabling and lamp positions rather than drawing a symmetrical face. The bells have real inner expansion walls and hot inboard liners; the image's warmer underside is from actual Blender lighting. Rims, fasteners, set-back vents and articulated hardware are separate geometry. Color deliberately follows load-carrying black steel, slate enamel, beige sacrificial plates and small orange service accents.

Compared with the sheet, the aft hardware and surface wear remain simpler, and the tip is an extraction attachment rather than the dossier hero's depicted loadout. This is a candidate for visual review, not a claim of match, collision clearance or runtime readiness.

## Editable and reproducible

Blender 4.3.2, metric, +Z up / -Y forward; provisional design scale. Only collection 01 is the vehicle; collection 02 is the studio. Headless reopen passed. 630 meshes, 38 curves, 10 named part groups and one stencil. Nine groups exercised in a modest 90-frame test; 312 object transforms changed at frame 25, then matched the first pose exactly at frame 90. A posed removal of the extraction module retained all 38 tested transforms to within 4.8×10⁻⁷ model units. Eight sampled structural parts passed manifold edge checks. No external image dependencies.

`blender -b -P author.py` rebuilds the model and renders; use `OUT_DIR` for the output folder, `BLOCK=1` for quick unshaded views or `RENDER=0` to skip the hero renders. `blender -b Bramble-EX63.blend -P review.py` reproduces the checks. Preview WebPs are derivatives of the Blender PNGs.

Blend SHA-256: `ca8a5d80a66845f3fcbbdf1a5dd37b1a34a9f0d2002dc03d5790a63be8555641`.

| File | Git blob |
| --- | --- |
| Bramble-EX63.blend | `6468a8b142ee178b938a09c2028259d49738c63f` |
| author.py | `39f3413fca027c5db6d6c5d327e6c097d1c646a7` |
| review.py | `36a09d3b49f659091dff85e478312bcb07b840a6` |
| review.json | `a8b4a7758bb06734b9ac069c5ea62ceb371a4bb1` |
| hero.webp | `f103493b28b35bae898c5751b5284453e22b9199` |
| front.webp | `f86115b2e036cc90e548c303b99dbff00d9e8b5c` |
| side.webp | `0362bee71b6c1a8a4a76eb834c19055b8043ab76` |
| rear.webp | `1533c9a1805d716d369f39b381ce2d52616c046e` |
| silhouette-check.webp | `4a99e96596d4abe07c00548b9c208b44bcb4140a` |
