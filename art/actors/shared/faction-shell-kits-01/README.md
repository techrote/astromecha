# ASTROMECHA: three interchangeable faction shells (WIP)

The exact [Common Chassis 01](https://github.com/techrote/astromecha/tree/54bc69c129447b83485481ea590c1327213cc6b1/art/actors/shared/common-chassis-01) is unchanged. Each kit has its own Blender authoring scene, a shell-only GLB, and a mount map. The assembled images show the shared frame beneath the new shell. These are original flat-faceted game assets under review, not three separate flight implementations.

| Kit | Shell triangles | Removable sections | Silhouette cues |
| --- | ---: | ---: | --- |
| NX-7 Viper | 1,824 | 16 | Narrow faceted canopy, open shoulders, tall swept fins and low magenta lift housings. |
| SX-Sigma Dronebinder | 7,424 | 15 | Broad chisel prow, staggered polygon tiles and angular lime interface openings. |
| KD-9 Sentinel | 7,088 | 18 | Layered ivory and slate plates, heavier canopy face and deep paired lift housings. |

The GLBs use one opaque palette material and one surface per removable section; gloss and emission are carried by embedded maps. No floating debris geometry, smooth shading, subdivisions or fillets. The authored Blender scenes retain independently editable geometry and swatches.

## Mount contract

Find named anchors in the chassis. Each shell-only GLB has `Kit__<anchor-name>` wrappers positioned at those same anchors in the chassis rest pose. Reparent each wrapper to the corresponding anchor with identity local transform; retain the rig on the chassis, not in the shell. To swap, detach or remove the old wrappers and attach the next kit. The chassis points in +Z in GLB and -Y in Blender. Do not keep multiple kits installed. No runtime dependencies, colliders, loadouts, destruction semantics, or gameplay changes are included.

The isolated Godot 4.7.2 check imported all three production GLBs in sequence, compared every mount pose to the unchanged chassis, turned the starboard nacelle and measured no opposite-side movement, removed every kit, and checked that the baseline chassis mesh instances were restored after each swap. This does not qualify collision clearances through the full animation range, real gameplay, or frame rate.

## Reproduce

In the download, the exact chassis is under `chassis/`. For repository checkouts, use `../common-chassis-01` from this packet directory, or give the verifier your absolute chassis path:

```sh
root="$PWD"
godot --headless --path "$root/verify" -s res://verify_shells.gd -- \
  "$root/chassis/ASTROMECHA-Shared-Chassis.glb" \
  "$root/viper/NX7-Viper-Shell.glb" \
  "$root/dronebinder/SX-Sigma-Dronebinder-Shell.glb" \
  "$root/sentinel/KD9-Sentinel-Shell.glb"
```

To rebuild Viper and Dronebinder, use `blender -b --python build.py -- /absolute/path/to/chassis` inside their folders; Dronebinder’s initial authored GLB can be repacked into the shipped format with `python verify/pack_palette.py source.glb optimized.glb` (NumPy and Pillow). For Sentinel use `blender -b --python build_sentinel.py -- --chassis /absolute/path/to/chassis`; Viper and Sentinel pack their exports directly.
