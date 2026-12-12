# MYR-9 Hiveframe · independent alternate cassette check

[Exact artist package](https://github.com/techrote/astromecha/tree/a4fd802cd93fa0d49130658b53082542fdb03190/art/actors/synthara/2026-12-12T0759Z-myr9-hiveframe), Blender blob `d24f9e89973c188e5c6f6cd8b5270a8d475bd5ba`. Blender 4.3.2. Run `blender -b hiveframe.blend --python-exit-code 3 --python alternate.py`. Source asset and game unchanged.

The service (teal) cassette is snapped to the art mount before testing, not the original violet assembly. Evaluated mesh surface intersections of its main sealed capsule against each ceramic petal were absent at all **90 integer frame poses / 180 comparisons**, including folded endpoints. A deliberately incorrect +0.20 m lateral and +0.04 m vertical shift provokes 60 surface-pair overlaps. [Script](alternate.py) · [actual transcript](result.txt).

The specific gap is the **insertion path**: clearance after snapping does not establish that a partially inserted cassette can get there, and the BVH here excludes tabs, terminal rims, fixed cage, inter-frame motion, and collision forces. Next add a bounded withdrawal/seat trajectory and audit those details before promoting a physical in-game swap. No requirement to add a new faction-wide animation or reauthor the model.
