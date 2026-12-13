# Row 3 · Heavy workframes

2026-12-13 04:42 UTC scheduled checkpoint. Source-pinned author-qualified skeleton, awaiting shepherd review; no owner approval or game admission. The exact checkpoint commit is the commit introducing this entry (and the cited assets); subsequent work must use the immutable GLB SHA-256 below and record its Git commit explicitly.

| Output | State |
|---|---|
| [Shared Heavy 01](skeleton-01/) | Frozen WIP pending sheath/silhouette review |
| Graven Cartel | Not started |
| Mycelis Expanse | Not started |
| Rimeward Circle | Not started |

[Five-view sheet](skeleton-01/workframe-views.jpg) · [Checksums](skeleton-01/SHA256SUMS) · [Godot evidence](skeleton-01/engine-verification.txt)

Immutable core GLB: `bbd046d30fe86a060ffe6b65ede2e5f1eef58b6373fbe957b2f2aedce67ceda3`. 1,136 triangles / 17 meshes / 29 material surfaces on the bare frame; separate opaque palettes are neutral visualization materials. The mesh generator emits only planar faces and straight edges with single-segment chamfers, and asserts flat face shading. Source nosed down Blender -Y; exported glTF nose +Z; model coordinates are relative layout units, not metres calibrated from concept art. `hardpoints.json` records parent, position, orientation and side.

Private reference comparison: Graven's low long side profile and two heavy fore housings map to the swept rails and underslung arms; bare prow lacks the faction's taller jagged brow. Mycelis' underbody lift gaps and forward manipulator placement read on the same frame; asymmetrical pods and folded carapace belong exclusively to the body kit. Rimeward's wide shoulder band and paired lift blocks carry over; its heavier side utility slabs are absent. The interior beneath all three top shells is occluded and the common spine is inferred. Main weakness: neutral cheek seats look low from the side, so bolt-on shells must provide the vertical stack without changing the arm/lift anchor positions.

Reproduce with `blender -b -P build.py`, then `python preview.py` for the contact sheet (Pillow); run `godot --headless --path . -s verify.gd` in `skeleton-01/`. GLTFDocument loaded the actual GLB in Godot 4.7.2. 18 named anchors verified, six animation tracks present, port motion 0.20016 units, zero starboard drift and zero position drift on tool detach. Max rest position error 9.46e-8 units. Visual check is in Blender; no game rendering, gameplay, collision, damage or performance claim.

Active shepherd directive: none. Next: review this baseline, then build one separate Graven shell against it (or apply a single evidence-backed repair if the shepherd directs it). No change to game, Gallery, other rows, or main.
