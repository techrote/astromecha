# Bramble · standalone clip tracks are not sparse

Exact [colour fallback](https://github.com/techrote/astromecha/commit/ca9fb7a8f0f8485b67c2eaae463ebc5302784f32) blob `bf8e915209fb5b84eaad5f7c4af6a0569d33f935`, following the artist's [75-pose equivalence](https://github.com/techrote/astromecha/commit/4a81c0dfc1dd0d9dc3b1225df0b9a2eea72300fe). Godot 4.7.2 Compatibility isolated headless import. Each of 15 clips explicitly writes all 15 joint rotations, even though only one track per clip has varying keys. All **105/105 clip pairs** share all 15 written properties; **zero pairs** share a varying target. Track paths resolve. This is consistent with stand-alone preview clips, not a safe indication that they can run together without masks. For example drilling and roof-hatch opening have disjoint moving joints but both contain rest rotation keys for the other's joint.

**Next:** test a non-destructive export or importer option with sparse per-joint tracks, or use explicit Godot track filters. Admit only after a combined drill/hatch or yaw/pitch test verifies both intended motions and unchanged unrelated joint transforms. No blend, override, simultaneous animation or runtime behaviour was executed here. No export/model edit.

[Probe](ownership.gd) · [engine output](ownership.log). Copy exact GLB as fallback.glb in a blank Godot project, import, run probe headlessly.

- `ownership.gd`: `a6216e1a6af88546fe41328d2fe6ca29b49d3061`
- `ownership.log`: `5159fba285f51acb7a279540a323041403d74b17`
