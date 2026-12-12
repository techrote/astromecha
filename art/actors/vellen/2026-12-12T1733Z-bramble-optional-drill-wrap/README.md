# Bramble · optional uninterrupted detached drill preview

Extend the prior [phase-preserving drill handoff](https://github.com/techrote/astromecha/commit/0190b1005c926d8b880d0c46d864844f6c7f59fe) and [verified clock/stop](https://github.com/techrote/astromecha/commit/75d8da2727b7bc54d29ce8942903c200a77bd29f). Source [Bramble fallback](https://github.com/techrote/astromecha/commit/ca9fb7a8f0f8485b67c2eaae463ebc5302784f32) `bf8e915209fb5b84eaad5f7c4af6a0569d33f935`, verify and put in scratch as bramble.glb. `python seam.py` reads the original GLB; `godot --headless --editor --import --path . --quit`, then `godot --headless --path . --script wrap.gd`. Reproduced in Godot 4.7.2. No source model or game changed.

GLB ends with the starting rotation (sign-invariant), but Godot imports keys at t=0 and t=.0333s with exactly the same pose. Simply making the original clip loop preserves a one-frame dwell; shortening to the last imported key does not help because that key is at 3s. For the optional **detached** clock, copy the quaternion sequence from its second key and shift timestamps earlier, then loop at 2.9667s. Only the duplicate first key's time interval is discarded. Port original clamp behavior unchanged when intentional stop is desired.

| Test mode | No movement in sampled wrap window | Largest 4 ms step |
|---|---:|---:|
| Original non-looping | 17/30 | 0.960° |
| Plain loop | 7/30 | 0.960° |
| Trim initial dwell then loop | 0/30 | 0.987° |

Each fixture retains the detached tool's world pose while reparenting under a rotated node. The replacement keeps the same visible cyclic angle path, not exactly uniform speed. This is a standalone preview of independent animation, not an exported rig default, live swap, inertia or collision claim. Use only if the artist/engine deliberately asks for periodic self-driven spin after detach, not on every detached part. [Raw seam data](seam.json) · [Godot evidence](test.log).
