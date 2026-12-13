# Mycelion MC-9 Covenant · Faceted actor study

Revision 02 removes the loose debris geometry only (2,148 triangles). Attached rear frame and rig are unchanged. No particles are bundled.
New ASTROMECHA asset from the supplied Covenant sheet. The silhouette uses a pointed ivory carapace, an oversized offset fore module, two angled thrust pods and an open asymmetric swarm frame. Wedges, straight chamfers, tapered polygon plates and straight-sided sensor caps throughout. No curved surfaces, smoothing, fillets, subdivision, or sculpting. Colours are simple material assignments, not a painted texture pass.

- **MC9-Covenant.blend**: Editable Blender source, grouped by joint. Individual parts remain loose mesh islands inside each section; hover and select linked in Edit Mode to isolate them. Frames 1–46 demonstrate the offhand and thrust gimbals.
- **MC9-Covenant.glb**: Y-up rigid articulated actor with 14 named rig/attachment nodes, 13 mesh sections and 10,596 triangles. All surfaces share one palette material with three embedded 16×1 maps (base colour, metallic/roughness, emission); one material surface per section. No bespoke runtime shader.
- **build.py**: Procedural source, including the exact planar part primitives. Runs with Blender in background and writes outputs alongside itself.
- **godot/verify.gd**: Imports and checks the GLB, including texture channels, an isolated elbow motion and a transform-preserving detach. Run from inside the unpacked directory with `godot --headless --path "$PWD/godot" -s res://verify.gd -- "$PWD/MC9-Covenant.glb"`.

This is an asset candidate, not yet added to the ASTROMECHA flight build. The included joint and detach check is not a gameplay, collision, appearance or target-GPU performance test. No collision shapes or runtime damage behavior included.
