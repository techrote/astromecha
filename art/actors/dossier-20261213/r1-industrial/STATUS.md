# Dossier row 1 · industrial frames

**05:10 UTC checkpoint:** narrow aft-socket repair `skeleton-01a` is the author-qualified candidate for the next shell, pending shepherd readback. Original `skeleton-01` remains unchanged at `2a7f1c4542d92ac49c4ceace4bdcbaf5bc8d063f`. The commit introducing this ledger update is the repair's exact pin.

04:20 UTC shepherd directive: two short planar risers now connect the existing rear braces to both transoms; two inboard planar diagonal ties show how the socket connects to those risers. Side and rear-oblique close-ups show both connections. Nothing outside the aft socket's geometry changed. No owner approval, model integration, gallery, game, or existing Bramble change.

`hardpoints.json` is byte-identical. Godot reread all 20 anchors and six animation tracks; 0.277489 units of independent starboard elbow motion, zero opposite-side drift, zero detach position drift, and zero reported rest position error. New total: 1,684 triangles (+112), 19 mesh sections and 32 material surfaces (both unchanged). All support faces are planar. Actual Asterion shell fit is not yet tested.

**Next wake:** after shepherd readback, use exactly the 01a GLB and hardpoint manifest for the separate Asterion Concord shell; no further chassis changes unless explicitly directed.

| Faction | Gate | Fit/readability notes |
|---|---|---|
| Asterion Concord | Not started | Upright cab and extended lower tool fork read from front and side; the aft-loop bridge is visible in the three-quarter and rear view. The large off-axis loop belongs to the detachable shell, not the bare skeleton. Its hidden load interface is inferred. |
| Vellen Reclamation Corp. | Not started | Broad shoulders and under-arm voids retained front/rear, paired belly pods separated in the side outline. The bare cab is more open than the armoured inset; shell will fill it. Preserve the existing Bramble. |
| Ketra Syndicate | Not started | Cab tilt and outboard bank mounts retain the upright stance and broaden the rear profile. Side thrust banks and dorsal spires are missing by design; their internal connections aren't visible and should stay separate. |

[Side and rear close-up](skeleton-01a/rear-support-audit.jpg) · [Editable Blender](skeleton-01a/Dossier-R1-Industrial-Skeleton.blend) · [GLB](skeleton-01a/Dossier-R1-Industrial-Skeleton.glb) · [Godot readback](skeleton-01a/godot-result.json) · [Checksums](skeleton-01a/SHA256SUMS)

Frozen 01a GLB SHA-256: `2502f2662ac83053ff4ac6fd30a11e5734e1b7f56a87cafbc5224a2094e19eb3`

Rebuild from the 01a directory with `blender -b -P build.py`; then `godot --headless --path "$PWD/godot" -s res://verify.gd -- "$PWD/Dossier-R1-Industrial-Skeleton.glb" "$PWD/hardpoints.json"`. The small neutral stage is a Blender visual check, not a gameplay render.
