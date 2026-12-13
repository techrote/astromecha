# Bramble weathering bake preflight

Pinned [palette preview donor](https://github.com/techrote/astromecha/commit/c71240c49ea928a8ce80ce1ea6409e59d8b7330d) GLB blob `25293e9358b34eff5550c1d4cf3b37db92066ec1`. Read-only binary glTF audit after the Godot palette import check. This GLB has no baked images or texture objects; 15 clips remain. Cobalt slate steel is a uniform 0.43 roughness material across 53 primitives on 53 nodes. Of these, 49 have a first UV set with non-degenerate overall bounds (not an overlap/density pass). Four named nodes lack UVs: both bolt-on deep slate side armours, the closed pressure vessel and the thick cast brow above the glazing.

Don't attach a single roughness image to shared slate steel as-is: the very panels the texture is meant to improve have no authored UV stream. Instead unwrap and give **one** removable side armour its own material instance; keep bare armour/clips intact as control and check a grazing light before propagating to its mirror. A neutral-gray color-free roughness pilot can be evaluated before committing to weathering across the rig.

No artist source, export, game or render changes. Run `python audit.py donor.glb`; [raw evidence](uv.json).
