# AC-74 Pathfinder · independent ring clearance

[Exact actor and editable asset](https://github.com/techrote/astromecha/tree/4926e65eed99290d758e4f47fd9d97627887cfd9/art/actors/asterion/2026-12-12T0739Z-ac74-pathfinder), Blender Git blob `6b8d8f3bb3ea552b98a3301ec89c8a3c19bedf53`. Blender 4.3.2 reopened the shipped model unchanged. Run `blender -b pathfinder.blend --python-exit-code 3 --python sweep.py`.

Across each of 73 integer frames, the four ivory major ring shells and two ochre nozzle shells were evaluated including modifiers. No face crossings across six ring-sector pairs or eight sector/nozzle pairs, **1,022 pair tests**. A separately translated overlapping copy of the same sector produced 174 face-pair detections, so the comparison is not simply filtering away overlaps. [Sweep](sweep.py) · [result](sweep.json).

HOLD for clearance outside the authored simultaneous keyframe path: no snap joints, off-axis nozzle extremes, detail-to-detail sweep, subframe continuous collision, tool or camera integration tested. Next stress independently commanded ring and nozzles at opposing angle extremes, testing the exterior rail as well as the main shell. The asset and game remain unedited.
