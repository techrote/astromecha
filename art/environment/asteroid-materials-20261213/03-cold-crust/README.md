# Cold crust · asteroid PBR trial 03

Original repeating dark blue-grey crust with short, broken ice seams. Rough matte stone stays dominant; the two nearest toroidal-cell distances form thin seams and lower roughness only around the ice. The fresh face is paler at equal tile scale, not emissive, translucent, displaced or a geological claim. Only 5.01% of texels exceed 40% in the authored ice mask. [Per-map hashes and wrap checks](maps-manifest.json).

[Matched Cycles lights and optional micro witness](Cold-Crust-PBR-Comparison.jpg). Thin pale seams remain legible while broad highlights move from left to right; fine sparkle is not necessary for this scale. The optional third panel uses 0.25 micro normal strength with 3× repeat, no distance fade. Same [fixture bytes as trial 02](https://github.com/techrote/astromecha/blob/905dfc86ccd18ecbb62e86c4a36f03a7de4b47e1/art/environment/asteroid-materials-20261213/02-metal-breccia/fixture.json): 38 triangles uncut, 54 with a 14-triangle cap; 1.5 fixture units per repeat. The cut's outer UV phase can differ from the hull; continuity in actual motion is not accepted.

- 512 RGB8 sRGB exterior and fracture base colours, linear OpenGL +Y tangent macro normal (gain 10.8), linear packed ORM (R=255 neutral/unmeasured AO, G roughness, B=0 nonmetal). No scene lighting or shadows baked.
- Optional normal and L8 roughness variation are separate. Keep both off by default; check faint ice-line temporal stability before trying more samples. No parallax, displacement, or new mesh.
- [Godot headless evidence](godot-result.json): exact four maps loaded, nine mip levels beyond base, stock materials configured. No actual Godot visual, flight shimmer, GPU time or gameplay claim.
- Rebuild: `python make_maps.py` (NumPy, SciPy, Pillow), `blender -b -P preview.py`, `python make_sheet.py`, `godot --headless --path "$PWD/godot" -s res://verify.gd`. Blender preview is regenerable and not part of game content.
