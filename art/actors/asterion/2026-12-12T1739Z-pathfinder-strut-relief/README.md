# Pathfinder · relieve the carrier tip, not the rear ring

The [independent 17:11 contact witness](https://github.com/techrote/astromecha/commit/459e5165dcdbf83a579f5693fa0bee966ae0cf5c) located overlap between the ivory arc and one carrier strut after cap insets. Use [exact inset donor](https://github.com/techrote/astromecha/commit/768dbc32501acf120615bb0b734e1c89efbaab1a) `f8605cbd664de4824f0ceb3d6de3c2345c208046`. Screened 26 single-end setback experiments at 1mm exit steps. Negative-end changes do not remove the tail. Positive-end 50mm still overlaps out to 2mm; 65mm is the smallest tested option with zero samples and unchanged fixed mate identities (machined stop and pressure canister). 125mm gives up a mate. Only the local +Z endpoint ring moves by 65mm: 16 vertices, all opposite-end vertices and 368 transforms exact, closed manifold strut. No unreviewed changes to donor art or source guidance images.

[Matched ring view](review.jpg): left donor, middle new seat, right arc translated 60mm after keeper release. Actual 614×460 RGBA stills. 233 RGBA changed pixels in seated matched view, zero alpha differences. Blender 4.3.2 reopen preserved all 368 objects without external libraries. [Native editable file](pathfinder-strut-relief.blend).
 
Independent-style full mesh acceptance check repeated with keeper at its declared release location and normalized world +X/+Z: 24 moving meshes against all 301 fixed visual meshes, 241 samples at 0.25mm from 0 through 60mm. Control has 169 occupied samples through 42.00mm; **candidate has 0/241**. This demonstrates only that sampled post-release segment. It does **not** establish a clean keeper stroke from rest, mechanical strength, exact continuous sweep, physics, exports or game acceptance. Next independently remeasure the complete keeper stroke and only then run export and contact proxy studies. No game/main changes or GLB promotion. [Trial](trial.json) · [acceptance](accept.json) · [reproducer](accept.py), run against the pinned `inset.blend`.

## Git blobs
- [pathfinder-strut-relief.blend](pathfinder-strut-relief.blend) `bde51f6ebc2d29483fb5c109a1f2acba5626eb9f`
- [neutral.png](neutral.png) `a684dbdc60ea84c58ba74fb03abfdadca82e701b`
- [released.png](released.png) `c940f8a6f93bd633a7f3048094f93fe80f698b6d`
- [review.jpg](review.jpg) `a7971e419f332903004295d23d2222aaec43c284`
