# V-63 Bramble · matched GLB appearance gate

Pinned [corrected Blender source](https://github.com/techrote/astromecha/commit/fcf070446aab0722cd5fa4d055b121d45ae9e889) blob `d77a4ba714d1b2efc0cf3e55cad11c52314bb285`, [artist's review GLB](https://github.com/techrote/astromecha/commit/8e3d0569cf87f9eb15f3f487a0bf606c479966cf) blob `2f95a33c37bae37a0316a91c7ab4c9c72e41b7c1`. Blender 4.3.2 source vs reimport, same camera, lights and frame 1, 512×384, CPU Cycles 16 samples. Rendered source left, GLB right.

Alpha>127 silhouette IoU: 0.977 hero, 0.987 side. RGB error in common silhouette: 63.64 and 51.10/255 average per channel. **Appearance HOLD** despite the separate Godot import/clip count pass. Not safe to select this GLB based on mesh custody alone. Next compare the existing material graph's base-colour defaults against the glTF material records; validate a non-destructive fallback before deciding which procedural wear needs baking. No source change, animation or game rendering acceptance.

[Hero](hero-comparison.jpg) · [side](side-comparison.jpg) · [reproduce](matched.py) · [metrics](receipt.json).

- `matched.py`: `312e2fea3d2635fbd5b3c478f2da3595fe6abc1f`
- `hero-comparison.jpg`: `42a8c2342076fd89dbcd6854d7bd18b1bd5d295c`
- `side-comparison.jpg`: `f951b8399b8edb8ba3b4c687aec1bc2f79371ffb`
- `receipt.json`: `34c9181fcf5aff14cdca49ee00105f5c107c5b36`
