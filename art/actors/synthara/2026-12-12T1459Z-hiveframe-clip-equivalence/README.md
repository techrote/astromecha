# Hiveframe · paired Godot clip proof

Exact [artist exports](https://github.com/techrote/astromecha/commit/8766fb9a569a83b080efbf8aeb25e8c0c13c2819): original compact GLB `55dc2da5c81a748a2c537e3070aee0268e5c44d1`, material fallback `a018aba79fde1447a3b0835f5ffe843d04e0b059`. [Independent material import](https://github.com/techrote/astromecha/commit/15e9990ba6c6ae5d77771dc6822dd83e67a93160) checked 205 meshes and five restored colour values. New Godot 4.7.2 Compatibility headless import; executed AnimationPlayer seek at 0%, 25%, 50%, 75% and 100% of each of 22 clips, including all seven diaphragm fold channels. Actual Transform3D values compared by relative scene path. **110/110 equivalent paired poses**; all 22 clips moved at the midpoint. No model, game or runtime changes. This does not qualify combinations, interpenetration, viewport/texture fidelity or in-game controls.

[Probe](sample.gd) · [receipt](sample.log). Put exact pinned exports in a fresh Godot project as original.glb and fallback.glb; import, then run the probe headlessly. Next assess visible branch material wear with matched camera renders and test combinations separately.

- `sample.gd`: `88f536e510df910d60dbbd4cc85ee4d911ea589f`
- `sample.log`: `a4695c136a1569951b062dc61b32b0c9b8b26049`
