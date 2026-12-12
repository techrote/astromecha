# Covenant Cluster 02 · authored pose and release witness

Blender 4.3.2 exact files: one-batch baseline [b8dc6e81](https://github.com/techrote/astromecha/commit/b8dc6e817e886eb9d28e9a71d36a624db882b420), blob `a3fa67a1de381740ca89dbf73574bc703000f8a3`; two-batch candidate [e1a0095a](https://github.com/techrote/astromecha/commit/e1a0095ac4978d220fde4253da86ac5118db0154), blob `c68d0855dacd068b2dffb2f426feebfa6566f8e4`. No asset changes.

All 16 world-matrix elements of the detachable root and its ClusterTrim_02 carrier are equal in the two variants at authored frames **1, 8, 17, 31, 45, 59**. At frame 31, unparenting the root while preserving world pose changed no evaluated vertex coordinates in either file. Moving the released root by (+.127, −.063, +.219) m then moved all 1,138 vertices with ≤0.215 µm residual. Descendant mesh count fell 23→15; vertex count remained 1,138. This is native editable-source custody and pose evidence, not animation replay, game physics, draw-call counts or performance. Only one root released; component-part clearances and debris colliders remain unverified.

[Probe](pose.py) · [baseline](base.json) · [candidate](batched.json). Run the probe against each exact Blender file with `blender -b FILE -t 2 --python-exit-code 1 --python pose.py -- LABEL`.
