# Carbonaceous rubble · Asteroid PBR trial 01

Original repeat-periodic procedural asset study for ASTROMECHA. Dark rubble, sparse pale fracture lines and a separate slightly paler cut-face coating. Movable lighting stays in the renderer, never in base colour. These are deliberately artistic values, not a claim about a real meteorite. Projection and mip/shimmer performance are not yet qualified.

[Matched render evidence](Carbon-PBR-Comparison.jpg): left-key and right-key control on the same uncut 38-triangle rock and its 54-triangle companion with a planar 14-triangle fracture face. Third panel repeats the left light with added micro normal at 0.31 strength, not a distance-fade implementation. Material detail visibly follows the lighting, and the micro change is subtle at this scale. The two hulls are test fixtures, not new gameplay rocks; no geometric displacement or runtime shader is required. Fresh face and exterior both use 1.5 fixture units per repeat at face-level planar UVs. Dominant projection changes across some seams; Godot lookdev and mip shimmer remain open gates.

| Files | Meaning |
| --- | --- |
| carbon-base.png, carbon-fracture-base.png | 512 RGB8 sRGB reflectance inputs. No AO or highlights baked. |
| carbon-normal-gl.png | 512 RGB8 linear tangent normal, OpenGL positive Y. Wrap-aware central finite differences, gain 9.6. |
| carbon-orm.png | RGB8 linear: R=255 neutral/unmeasured AO, G=roughness, B=0 nonmetal. Set G as roughness in Godot. |
| carbon-micro-normal-gl.png, carbon-micro-roughness.png | Optional RGB8 tangent normal and L8 roughness signal. Keep off by default; compare a lower-memory 256 px copy and distance fade before selection. Not necessary for the stock material. |

[Generator, exact seed 202612130415](make_maps.py) · [Per-map hashes, wrap deltas and conventions](maps-manifest.json) · [Neutral fixture mesh](fixture.json) · [Headless Godot import/mip check](godot-result.json). All sampled fields are periodic by construction. For example, base-colour wrap mean deltas are 1.11/1.39 out of 255 compared with interior 1.03/1.05; this is not a guarantee against visible UV islands. No roughness inversion; zero metallic is deliberate across both surfaces.

Run from this package directory:

    python make_maps.py
    blender -b --python preview.py
    godot --headless --path "$PWD/godot" -- --verify

Python requires NumPy, SciPy and Pillow; Blender generates the editable packed-material comparison scene, not checked in alongside the same textures. Godot 4.7.2 successfully loaded four control maps and nine mip levels per map in an isolated Compatibility project, configured the stock material and generated fixture UV tangents. For visual verification, launch without --headless or --verify; headless result does not measure appearance or timing. Independent next check: close/flight frames and moving lights, both normal polarities and optional mip fade against stock PBR, no performance claims without a GPU measurement.
