# Hiveframe · independent simultaneous-joint probe

Exact [compact colour fallback GLB](https://github.com/techrote/astromecha/commit/8766fb9a569a83b080efbf8aeb25e8c0c13c2819), blob `a018aba79fde1447a3b0835f5ffe843d04e0b059`, following [110 single-clip pose checks](https://github.com/techrote/astromecha/commit/f788484c0c6688584ed48769c2bacfa6e5b0b43c). New Godot 4.7.2 Compatibility headless scene: all 231 clip pairs explicitly share all 22 rotation tracks, but no two clips share their varying path. Sequentially seeking `Flower_rise` then `Diaphragm_fold_00` at 1.875 s resets the flower by **0.41963 radians**. Copying only those two varying tracks into an in-memory scratch animation keeps the flower, petal and unrelated bell witnesses within **0.00070, 0 and 0 radians**, respectively, of the expected controls. That is a practical filtered pairing witness, not a live game blend, collision, device or full rig test. No source model or runtime edited.

[Track audit](ownership.gd) · [paired playback probe](pair.gd) · [ownership results](ownership.log) · [paired result](pair.log). Next test opposing diaphragm pairs and translation/rotation collisions; only then propose runtime export-track filtering.

- `ownership.gd`: `a6216e1a6af88546fe41328d2fe6ca29b49d3061`
- `pair.gd`: `4639c02a1b5d4fd0403456ea2f85761b30d8f6b5`
- `ownership.log`: `b9231ba52eb4e309ae6e54a7e9a822ea5ddacb3c`
- `pair.log`: `64cddcd6f891c9e44e223a3d9c5681069629996b`
