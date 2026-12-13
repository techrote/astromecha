# Luminant Covenant 01a · local wing-root fit correction

Preserves [Luminant 01](https://github.com/techrote/astromecha/tree/f28e64938f21580ee568e5022623fbbc56c1a1b5/art/actors/dossier-20261213/r2-modular/luminant-covenant-01) and the unchanged Modular 01 core. The 07:36 UTC shepherd review found teal chassis tongues protruding through the wings. This repair confines new geometry to local, planar tongue caps and lip/retaining-chord shrouds on the same detachable sections. The small stepped root joints remain legible, but no longer expose the contrasting teal tongues across the wing faces. The bow, open halo, wing tips, pivots, material count and outline extremes remain unaltered by design. The underside stays mechanically open.

[Matched hero, front, side and rear before/after](fit-before-after.jpg) · [Full review sheet](Luminant-Covenant-01a-Views.jpg). These are original-model Blender views, not a claimed game-camera test.

Shell grew from 1,176 to 1,648 triangles; still 15 rigid modules / surfaces. Godot 4.7.2 verified matching core SHA-256, 15 exact mounts, port displacement 0.177190244, and zero opposite drift, maximum attach/detach error or orphan shell meshes. Static assembled GLB is only a view artifact. Independent 01a review remains pending. No gameplay, collision, or FPS claim.

For reproduction, copy the frozen sibling skeleton GLB and hardpoints.json next to build.py, then run `blender -b -P build.py`, `python sheet.py`, `godot --headless --path godot -s res://verify.gd`, and `sha256sum -c SHA256SUMS`.
