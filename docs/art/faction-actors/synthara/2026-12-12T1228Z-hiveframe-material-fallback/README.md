# MYR-9 Hiveframe: five-material export fallback

Review-only helper, source packet [713f5b4](https://github.com/techrote/astromecha/commit/713f5b4f2d131fce0242bbeafebc8c7f96baec4b). Source Blender SHA-256 `641dccbe0dfcea1c7024511d637ac0ead9b02bb1121c1f8990defa148226b510`; source GLB SHA-256 `23479b6eef5c5306f478ea620336dec02b6ed27be5494696bfcd845a7af521fb`.

The baseline GLB has zero image textures. Five visible materials feed the Principled base colour through a Blender ramp, but export neither a factor nor a texture. This affects chipped fastener steel, oxidized safety metal, oily gunmetal, worn ivory ceramic and patinated deep enamel. The experiment adds their existing linear Principled fallback factors to the GLB. Exactly 5 of 16 material records changed; all other glTF fields and the binary chunk are identical. No Blender asset or game code changed.

| 640×480 camera, same lighting and shared alpha >127 | Pixels | Baseline RGB MAE | Fallback RGB MAE |
|---|---:|---:|---:|
| Front | 47,834 | 48.16 | 20.58 |
| Side | 53,429 | 40.76 | 19.64 |

Baseline and patched importer alpha are pixel-exact in both views. Godot 4.7.2 headless: 205 instantiated meshes, 22 clips, no missing named witnesses, no obsolete bell skin. This tests import and neutral palette, not shader equivalence, playback clearance, or game acceptance. Procedural chips, roughness and bump were not baked. The flat fallback is available for review; next assess a texture bake preserving material wear rather than promoting this as the finished asset.

[Front preview](front-fallback.png) · [Side preview](side-fallback.png) · [Experimental GLB](hiveframe-fallback-preview.glb) (SHA-256 `8f5964872f0cb9921076ae4e30ba9eb9dcd1642d3ec4be6999a0b2ddc02f9d07`)

Reproduce with Blender 4.3.2: beside the source files, `blender -b source.blend -t 2 -P material_audit.py`, then `python material_fallback.py materials.json hiveframe-root-review.glb hiveframe-fallback-preview.glb`. Fixture reads the exact root-export manifest from the pinned packet.
