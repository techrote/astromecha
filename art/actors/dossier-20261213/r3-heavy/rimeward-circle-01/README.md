# Rimeward Circle · removable body pack 01

Separate frost-armoured shell kit on the unchanged [Heavy 01 skeleton](https://github.com/techrote/astromecha/tree/74b38dd4081c38415f2f642c98ede25b94f233e5/art/actors/dossier-20261213/r3-heavy/skeleton-01). The thick white brow and paired forward-raked manipulators preserve the front view's broad shoulder line and clear underarm gaps. The high squared aft utility packs and blue downward lift facets give the side and rear a distinct two-level silhouette. The reference has more articulated panel breaks and a round top instrument; it is represented by a short planar blade here, not traced with curves. Aft pack service routing is partly occluded, so the rear panel/grille layout is interpretive.

3,000 shell triangles, 16 independently removable mount sections, 16 material surfaces using one packed palette material. All facets are flat; no loose garnish, curves, smoothing, sculpting, subdivisions, or functional hardware. The editable .blend and kit GLB are shell-only; the assembled GLB is a static witness.

Godot 4.7.2 imported all 16 mounts and reported 0.200162679 displacement on the actuated port side, zero opposite drift, zero mount/detach transform error and no orphan shell meshes. Independent shepherd review pending. No gameplay, frame-time, collision or owner acceptance claims.

To reproduce, copy the exact skeleton GLB and hardpoints.json from the pinned skeleton directory next to build.py. Run `blender -b -P build.py`, `python sheet.py`, `godot --headless --path godot -s res://verify.gd`. Validate repository artifact bytes with `sha256sum -c SHA256SUMS`.
