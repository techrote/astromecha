# Hiveframe petal and conductor: paired release screen

[Pinned artist model](https://github.com/techrote/astromecha/commit/71e36a4e5e72ef36a46bd7cf55c9a5f766563d15), Blender blob `52e699e73c6b914237a1579a9aeaa673766b60aa`. Follows the [mounted-contact audit](https://github.com/techrote/astromecha/commit/fbc55c1038128701e0035b90b8c342c30f5836a3). Treat each ceramic petal and its owned conductor as a rigid pair, with other meshes frozen. Screen all seven at frames 1,45,90, along plan-outward radial, positive world Z lift and their normalized diagonal. 61 sampled offsets per path (0–300 mm by 5 mm), 63 paths and 3,843 distinct pair-placement samples. The named hub contact at the start is retained rather than filtered.

- **Positive Z lift:** no named non-hub triangle intersections in 21 sampled paths. Last sampled hub contact lies between 55 and 100 mm.
- **Radial:** an additional ceramic contact at frame 45 for petal .001, 65–145 mm. Last hub contact 40–90 mm.
- **Diagonal:** an additional ceramic contact at frame 45 for petal .002, 150–275 mm. Last hub contact 45–55 mm. Faster exit from the hub does not guarantee neighbor clearance.
- All trials are surface-clear at the last sample. Before authoring detachment, test a lift-first stroke with margin against the complete continuous animation and subsequent debris poses. These are fixed-pose surface witnesses only, not containment, simultaneous release, game physics or an attachment design.

[Reproduce](release.py) with the pinned model as `donor.blend`; [all poses and contacts](release.json). Blender 4.3.2. No actor, rig, game or export files edited.
