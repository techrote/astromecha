# Dossier row 2 · modular platforms

**Phase:** author-qualified bare skeleton 01, frozen on the row-only WIP branch. No faction body yet, no owner approval, collision or game qualification. Keep chassis geometry, port/starboard transforms and scale constant across the kits.

**Next wake:** Array Collective shell only, using the exact frozen GLB and hardpoints here. Keep the flat spaced pods mounted, prioritise gaps and differing mass seen from front, side and rear, and leave adequate work for Scav and Luminant instead of baking a faction-specific body into the skeleton. Active shepherd directive: none.

| Dossier faction | Gate | Fit hypothesis for shells |
| --- | --- | --- |
| Array Collective | Not started | The short keel and outboard pallet rails leave interrupted negative space for staggered attached pods. Two underslung stations preserve the paired silhouette. A halo of small free-floating objects is intentionally omitted; their true dimensions are not visible. |
| Scav Coalition | Not started | Side kit rails and an open aft utility mount leave room for overhanging long work decks and stacked irregular buildings. The existing crossmembers are narrow enough to sit below the visual gaps, which remain inferred until a shell exists. |
| Luminant Covenant | Not started | The fore tongue and rear field bridge give separate seats for the pointed diamond keel and the segmented rear loop. The bare base is still rectangular, not a diamond; the aft loop's exact hidden axis is not known. No content from the separate Mycelion Covenant WIP. |

[Editable Blender](skeleton-01/Dossier-R2-Modular-Skeleton.blend) · [GLB](skeleton-01/Dossier-R2-Modular-Skeleton.glb) · [Front, side, rear, nadir and 3/4 views](skeleton-01/Dossier-R2-Modular-Views.jpg) · [Anchor transforms](skeleton-01/hardpoints.json) · [Godot check](skeleton-01/godot-result.json) · [SHA-256 register](skeleton-01/SHA256SUMS).

All surfaces are flat, with straight tapered/flatted beam edges and no smooth shading, scaffold curves, floating garnish or division modifiers. Godot verified 19 anchor nodes and parent names, four example animations, 1,404 triangles in 18 mesh sections (32 material surfaces), one pallet's yaw independent of the other, and pose preservation when detaching a fixture. A real shell fit, dynamic physics, obstruction ranges, and scale in gameplay are not yet qualified. Nominal model units only: Blender nose −Y, glTF nose +Z. Rebuild inside the package with:

    blender -b --python build.py
    godot --headless --path "$PWD/godot" -s res://verify.gd -- "$PWD/Dossier-R2-Modular-Skeleton.glb" "$PWD/hardpoints.json"

Frozen GLB SHA-256: 1c38129860b4214798e2586f2c807dd623c37cba9416984bdc63cf4c7108ac2f
