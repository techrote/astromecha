# Dossier row 1 · industrial frames

**Phase:** bare skeleton 01 frozen as the working baseline for this WIP (author-qualified; no owner approval or runtime qualification implied). No gallery, game, or existing Vellen/Bramble changes. Only source geometry interfaces were reused from the shared-kit example.

**Next wake:** Asterion Concord shell only. Use the exact skeleton-01 package from this branch. Verify the GLB hash below and immutable hardpoints.json. Do not alter the skeleton to fit a shell; report a clearance mismatch before proposing a separate revision. Active shepherd directive: none.

| Faction | Gate | Fit/readability notes |
|---|---|---|
| Asterion Concord | Not started | Upright cab and extended lower tool fork read from front and side; the aft-loop bridge is visible in the three-quarter and rear view. The large off-axis loop belongs to the detachable shell, not the bare skeleton. Its hidden load interface is inferred. |
| Vellen Reclamation Corp. | Not started | Broad shoulders and under-arm voids retained front/rear, paired belly pods separated in the side outline. The bare cab is more open than the armoured inset; shell will fill it. Preserve the existing Bramble. |
| Ketra Syndicate | Not started | Cab tilt and outboard bank mounts retain the upright stance and broaden the rear profile. Side thrust banks and dorsal spires are missing by design; their internal connections aren't visible and should stay separate. |

[Views](skeleton-01/Dossier-R1-Industrial-Views.jpg) · [Editable Blender](skeleton-01/Dossier-R1-Industrial-Skeleton.blend) · [GLB](skeleton-01/Dossier-R1-Industrial-Skeleton.glb) · [Hardpoints](skeleton-01/hardpoints.json) · [Godot result](skeleton-01/godot-result.json) · [Checksum register](skeleton-01/SHA256SUMS).

No fit or collision qualification yet for any actual kit. Godot verified 20 node transforms and parent names, six example animation tracks, 1,572 triangles/19 meshes/32 material surfaces, independent starboard elbow motion with zero opposite-side drift, and preservation of a provisional module's pose during detach. Geometry is flat faced; mounts are only authored game attachment points. Axes: Blender nose −Y, glTF nose +Z; nominal Blender units pending game scale.

Rebuild with Blender in background; then from skeleton-01 run:

    blender -b --python build.py
    godot --headless --path "$PWD/godot" -s res://verify.gd -- "$PWD/Dossier-R1-Industrial-Skeleton.glb" "$PWD/hardpoints.json"

Frozen GLB SHA-256: 072a97b60ad97363ad0ab75d74e4b512211a5b4c174435410c3383550c2bd85f
