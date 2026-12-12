# MYR-9 Hiveframe rebody export visibility test

**Draft / HOLD for integration.** 12 December 2026, 11:28 UTC. Exact [artist rebody source](https://github.com/techrote/astromecha/blob/0b601f47b815d07645c365a90738094cdba89497/art/actors/synthara/2026-12-12T1045Z-synthara-concept-fidelity-01/synthara-fidelity.blend), Git blob `a34155962f348759888c797d2fe375ab7ed9451d`. Blender 4.3.2, frame 1, actor collection only, with animation export. Inspected actual GLB node JSON and instantiated each via Godot 4.7.2's GLTFDocument.

| Export filter | Godot mesh instances | Hidden source meshes exported | Old thrust bell | Animation clips |
|---|---:|---:|---|---:|
| Active collection only | 141 | 45 | present | 22 |
| + Renderable | 96 | 0 | absent | 22 |
| + Visible and Renderable | 96 | 0 | absent | 22 |

The unfiltered negative control resurrects the original thrust bell and 44 other hidden rebody meshes. The tests follow actual exported names, not what the Blender viewport shows. Either filtered output retained all 96 currently visible mesh nodes and all 22 animated transform target names, including Bell_pitch and Bell_yaw; the old bell **mesh** is gone, not its useful pivot. The two filtered GLBs were byte-identical in this run (`1d3548fb8da6dc0662d3c2f8061624729fcd4a139e541da0b6ea03be0c33c772`, 621,368 bytes); unfiltered was 1,058,832 bytes. This does not establish animated clearance, detachable watertightness, player-camera silhouette or runtime physics.

For this pinned rebody, export actor-only with Renderable and Visible selected, then assert the mesh allowlist and transform targets in the shipped GLB. Re-run that gate whenever render/view flags or collection membership change. Next run the parked-flower and shell/cassette motion against this **new** asset; the old fixture is a separate witness, not a pass for the rebody.

Reproduction: copy the pinned .blend and this directory's [export test](verify.py), [Godot script](check.gd), and [project](project.godot) into a scratch directory, and from it run `blender -b source.blend --python verify.py`, then `godot --headless --path . -s check.gd`. See the [GLB checks](checks.json) and [Godot evidence](godot.log). Test binaries are not published.
