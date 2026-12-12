# Covenant · preserve independently posed joints during review

The exact [fallback Covenant GLB](https://github.com/techrote/astromecha/commit/8990ca57b8ac2462687bb90898b1d6d426ebe5bb), blob `1e2deb6a99cf8482325206f2d9eb19ce6b33f325`, stays unchanged. This is a Godot 4.7.2 headless review fixture following [track ownership evidence](https://github.com/techrote/astromecha/commit/282401fa2cc483bc21ba7bdb5cf8a13bd8f997c6), not a game change or a new export.

The fixture duplicates the imported animation library before edits. It removes only rotation (antipodal signs allowed), position or scale tracks whose every key agrees with the target's untouched rest pose within 1e−6. That removes 306 rest tracks across 18 clips and preserves all 18 moving clips. Results:

- **Single operation:** all 90 combinations of clip and sample time match exactly on all 282 local transforms (five normalized time samples per clip).
- **Sequential midpoint posing:** 306 ordered pairs hold both expected moving transforms with the sparse copy and `stop(true)`; all 306 reset the first operation using the unfiltered library. Use an explicit return to the captured rest pose when the whole actor should reset; checked exact on all 282.
- **Adverse control:** same sparse library but ordinary `stop()` also loses the first action on all 306 pairs. Pruning alone is insufficient.

To reproduce, place the pinned fallback asset in an isolated directory as `covenant.glb` with [project.godot](project.godot) and [sparse.gd](sparse.gd). Run `godot --headless --editor --import --quit`, then `godot --headless --script sparse.gd` ([pass](keep.log)); add `-- --reset-stop` for the expected exit-1 [control](reset.log). This tests independent pose retention at selected times, not animated blending/detached collision or gameplay. Next review a parent-child manipulator pair across a timed blend, inspecting global socket poses; keep the standalone fixture separate from game code.
