# MYR-9 compact blossom: detach custody

[Artist source](https://github.com/techrote/astromecha/blob/71e36a4e5e72ef36a46bd7cf55c9a5f766563d15/art/actors/synthara/2026-12-12T1259Z-hiveframe-compact-blossom/hiveframe-compact-flower.blend), Git blob `52e699e73c6b914237a1579a9aeaa673766b60aa`. Independent Blender 4.3.2 check; source remains unchanged.

The dorsal detach root contains 17 of 250 mesh descendants of ActorRoot, so keeping the old root subtree visible while also spawning the flower would duplicate 17 meshes. Reparenting the dorsal root to world with an explicit matrix copy preserved all 16 matrix elements of all 17 meshes exactly at frames 1, 28, 54, 76 and 112 (1360 checked elements). The 17 raw mesh databases had zero non-manifold edges. [Measured results](synth.json); [reproduce](synth-flower.py) against the exact artist file.

This verifies static world-transform custody and mesh edge incidence for the dorsal detachment only, not self-intersections, full swept clearance, angular velocity preservation, detached physics or GLB runtime parity. Next: export the same source with a detached-frame fixture, and verify draw visibility belongs to exactly one live instance per petal. Tags: compact blossom, detachable dorsal, static pose equivalence.
