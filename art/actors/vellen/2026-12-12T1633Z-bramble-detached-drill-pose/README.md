# Bramble · separately own the detached drill clip

The [helper verified transfer without snapping](https://github.com/techrote/astromecha/commit/c5293bf43402be42c76b019f406a04ac67926235). This isolated Godot 4.7.2 review scene tests a follow-on alternative: transfer the authored drill rotation to a debris-local track so it can continue, rather than forcing it to freeze. Exact [fallback GLB](https://github.com/techrote/astromecha/commit/ca9fb7a8f0f8485b67c2eaae463ebc5302784f32) `bf8e915209fb5b84eaad5f7c4af6a0569d33f935` stays unchanged.

Use actual imported drill-spin data and a non-identity receiving parent. Stop the imported source mixer from writing, reparent the tool with world pose retained, copy just the drill rotation path relative to the transferred tool's root and create a separate body owner for the wrist channel. At five transfer phases:

- One subtree and preserved spin/world pose at handoff. In all five cases the original actor-root drill path no longer resolves, while the new root resolves the exact same drill instance.
- Body wrist changes without moving the transferred tool base or disturbing the drill's local phase. Debris-local seek matches the authored quaternion within 6×10⁻⁸ sign-equivalent Euclidean difference.
- Freezing is a valid art choice, not continuation: as adverse comparison it differs from the expected advanced spin by at least .33 in the same quaternion metric.

This leaves both freeze and continue as reviewable variants; select in game design later. No full mixer rebinding, physical torque, speed decay, timing jitter or force transfer is validated. Files: [minimal project](project.godot), [fixture](transfer.gd), [five results](test.log). Reproduce with pinned asset named `bramble.glb`, `godot --headless --editor --import --quit`, then `godot --headless --script transfer.gd`. No main/game/export edit.
