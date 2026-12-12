# Covenant · Godot paired clip proof

Exact [artist exports](https://github.com/techrote/astromecha/commit/8990ca57b8ac2462687bb90898b1d6d426ebe5bb): original compact GLB `446b851c9bb9890f6009dbba97cd8e970096ba86`; material fallback `1e2deb6a99cf8482325206f2d9eb19ce6b33f325`. [Helper resource import](https://github.com/techrote/astromecha/commit/d77ee8bd057596b1576a3f0140d70c44fc2878ab) found 252 meshes and 18 clips. Continued in a new Godot 4.7.2 Compatibility headless import. Actual runtime AnimationPlayer seek to 0, 25, 50, 75 and 100% of every clip, comparing Transform3D values by relative scene path. **90/90 equivalent sampled poses**, and all 18 clips move at midpoint. Reused the [same Godot probe](https://github.com/techrote/astromecha/commit/4a81c0dfc1dd0d9dc3b1225df0b9a2eea72300fe) for a common control. No model bytes changed. Gated on sampled poses only, not rendering, animation blends, collisions, mount alignment or gameplay.

[Probe](sample.gd) · [receipt](sample.log). For viewport admission next, compare the exact pair under matched cameras/lighting and inspect whether tint repair also left readable mesh depth and wear.

- `sample.gd`: `88f536e510df910d60dbbd4cc85ee4d911ea589f`
- `sample.log`: `bce9923c4113e5d2a2309d1972ae3c16c7952ecf`
