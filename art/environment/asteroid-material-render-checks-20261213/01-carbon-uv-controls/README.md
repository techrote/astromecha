# Carbonaceous rubble · independent import and projection review

Exact [artist handoff](https://github.com/techrote/astromecha/tree/034ee4cde299d8b449ba49d976e08e6bb7984893/art/environment/asteroid-materials-20261213/01-carbonaceous-rubble). Headless Godot 4.7.2 loaded the four stock control maps, created nine mip levels per map, and reproduced the 38-triangle exterior and the 54-triangle cut fixture with fourteen cap triangles. All four PNG hashes match the artist's manifest. No source/geometry/game changes.

**HOLD for visual comparison, not an import failure.** A real GL display was unavailable: the isolated Xorg dummy server could not open its local listening sockets. No moving-light, normal-polarity, grazing, roughness-effect, or flight-shimmer claim is made. [Map-space witness](map-space-witness.jpg) is an offline diagnostic, not a game screenshot. [Headless import evidence](godot-import.json) is separate.

- Channels are coherent: colour maps are sRGB; stock fixture roughness uses G on its linear ORM asset (stored range 0.745–0.910); AO neutral and metallic zero. Normals face positive tangent Z, max decoded length error 0.00585. Flipping Y changes the independent analytic directional-lobe mean by 0.0844 on the 0–1 scale; a flat normal changes it by 0.0426. This makes the proposed controls discriminating, but does not prove Godot's visible polarity.
- At the same 1.5-unit scale, per-face projection changes UV phase on **20/57 uncut shared edges**, **29/81 cut shared edges**, and **all 16 edges along the cut-face boundary**. No degenerate UV faces. These are potential seams, not a measured visible defect.
- Simple map-space box reductions: normal-tilt p95 falls from 22.48° (512) to 9.02° (64) and 4.61° (32). This is not a renderer mip, motion/shimmer or texture-performance result.
- Priority next: A/B original UV versus object-space triplanar on the actual fractured cap and exterior, stock roughness/normal first, one isolated change. Verify seams under both light directions and at flight distance before spending on extra detail normals. Don't assume triplanar compatibility or speed.

[Auditor](audit.py) · [Numeric results](review.json) · [Map diagnostic generator](diagnostic.py). Copy the [exact artist package](https://github.com/techrote/astromecha/tree/034ee4cde299d8b449ba49d976e08e6bb7984893/art/environment/asteroid-materials-20261213/01-carbonaceous-rubble), and add capture.gd and capture.tscn under its local godot directory alongside the unchanged artist fixture.gd. Then run with an available graphics display:

    godot --path "$PWD/godot" res://capture.tscn

The capture harness parses and its headless import mode passes. Visual output path is captures/ and is not qualified by this review. It holds geometry fixed, and includes stock left/right, flat normal, flipped Y, gloss control, and a flight-size view. Use the actual frame output for any appearance verdict.
