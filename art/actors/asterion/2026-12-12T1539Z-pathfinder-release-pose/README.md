# Pathfinder · ring arc release-pose study

Reopened the exact [capped relief model](https://github.com/techrote/astromecha/commit/459cd2a52da621f026249e72c050b731e9723947), Blender blob `659b724e079becf447513821e8ec2755c7f42390`. The [independent straight-staging packet](https://github.com/techrote/astromecha/commit/68205498684670b86e90393658ced97443ef96a1) ruled out sideways pre-shift. Keep the authored hero and exact rig unchanged here; this tests whether a materially different release can salvage the arc without another geometry edit.

After setting the authored keeper release pose, compare all **24 moving × 301 fixed visible Blender meshes**. The straight 45° reference reproduces the 42 mm carrier and 16/17 mm cap last sampled intersections. Try ±4/8/12/16/20 mm of world-Z lift at 1 mm intervals, then 110 mm of that same exit ray. Also try ±1/3/6° about the ring arc authored root around each world axis, seven lead-in poses and 111 exit poses each. None clears the lead-in: the initial overlap is not just an endpoint artifact.

- +20 mm lift reduces the exit carrier overlap tail from 42 to 28 mm and removes cap .007 from the exit leg, but cap .002 persists through 13 mm and all 21 lift poses overlap.
- Either signed 6° Y rotation removes both caps from the exit leg but worsens the strut to 56–57 mm; all seven prep poses overlap.
- Positive X rotations at 3° and 6°, and negative Z rotations at 3° and 6°, introduce/nontrivially retain the carrier stop through the 110 mm test boundary.

**Hold:** these are sampled surface intersections, not continuous clearance, containment checks or simulated forces. Do not publish any of these paths as a working service animation. Avoid more combinatorial staging sweeps on the same starting mesh: next identify the specific contacting triangles at the released seat and test a retractable cap or separable guard in scratch while preserving the visible assembled ring.

[Lift probe](lift.py) · [lift measurements](lift.json) · [rotation probe](rotate.py) · [rotation measurements](rotate.json). Blender 4.3.2 headless; no model or game edit.
