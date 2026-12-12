# Hiveframe: isolate per-asset animation optimization

**Candidate import-setting fix only.** Pin exact unchanged [control](https://github.com/techrote/astromecha/commit/8766fb9a569a83b080efbf8aeb25e8c0c13c2819) GLB blob `a018aba79fde1447a3b0835f5ffe843d04e0b059` and [quarter-yaw](https://github.com/techrote/astromecha/commit/49f40b097ff7ee6526050ac52befb0b32dc756c4) blob `fc1cfbef5fb1b9af4be9aff066f076d6c7b53d4b`. The [previous check](https://github.com/techrote/astromecha/commit/6ddcafd6b6cc0406fd023024dfe46cd8e201dfd5) pinned the raw/import discrepancy. Use Godot 4.7.2 standalone, same 30 Hz import rate and exact geometry.

| Bell yaw import | Default | Optimizer disabled for imported AnimationPlayer |
|---|---:|---:|
| Control / quarter keys | 85 / 40 | 114 / 114 |
| Shared times | 32 | 114 |
| Maximum quarter ratio error | 0.04580° | 0.000000514° |
| Control deviation from its raw curve | 0.16170° | 0.00841° |

10,001 samples on the shared time interval; unchanged source ratio error 0.000000179°. Disabling the optimizer restores the ratio in this fixture, but 30 Hz sampling still has a small raw-curve error and retains more keys. Do not globally disable optimization for the game or assume the animation format/physics is admitted. The detached sockets, combined pose and gameplay are not retested here. No actor or game files changed.

[Default](qc-default.json), [opt-out](qc-off.json), [comparison](compare_unbound.py), [dump](dump.gd). Save the pinned files as `control.glb`, `quarter.glb`; import with `godot --headless --editor --import --quit` and dump both with `godot --headless --script dump.gd > keys.log 2>&1`. Repeat in a clean sibling project with the imported files' settings transferred, replacing only `_subresources={}` with `_subresources={"nodes":{"PATH:AnimationPlayer":{"optimizer/enabled":false}}}`. Keep both settings and reimport to get a fresh cache. [Godot scene importer source](https://github.com/godotengine/godot/blob/master/editor/import/3d/resource_importer_scene.cpp). Next only consider asset-local opt-out if the game needs that stricter tolerance, and then measure the clip-set size and combined import.