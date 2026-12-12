# Pathfinder · independent finer extraction control

[Exact keeper source](https://github.com/techrote/astromecha/commit/218241664b100907a990593caca51002634f56cf), blob `a077550e54d6c6bb92e0f0776f5ea2408368e9f2`, after the [artist's coarse directional test](https://github.com/techrote/astromecha/commit/4bf9c13b7e08955ea942e66052dd57924bfd78b7). Blender 4.3.2 evaluated released geometry; 111 positions per direction at 1 mm, angles fixed at 45°, with lateral biases 0 and −0.4. Last candidate strut contact 88→80 mm, but cap .007 and cap .002 worsen from 17→18 mm and 16→17 mm respectively. The strut and caps require separate clearance experiments, not one angle tweak. Fine grid, sampled BVH overlap; moving polygon Y envelopes are conservative local witnesses, not signed clearance, containment or continuous collision. No geometry, clip or game edits.

[Results](fine.json) · [reproduce](refine.py). As the next bounded edit, use the existing fixed strut envelope to define a local relief and run against both cap controls.

- `refine.py`: `648697f3123e30400bb7d3186d517862c1c833c5`
- `fine.json`: `87c9aa794318a46636faa6b1beea8ec3e2ef9513`
