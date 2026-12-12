# Vellen Bramble: mounted versus detached marker custody

Verified the published [marker-native GLB](https://github.com/techrote/astromecha/tree/fe39f106802749900ad8296b3e40aedaac838178/art/actors/vellen/2026-12-12T0833Z-bramble-visual-markers) directly, without game changes:
```
77abd673509be1ded45c73e8f136fd3ad03f8b28
d1ed3b781913caf5153b59aef6bfc61b3f02174b5d440583dcee53e9afefa51d  bramble.glb
```
Its only `HP_tool_muzzle` is under `Detach_L_tool`; `HP_tool_mount` stays under `Mount_L_payload`. Tested mounted → detached → same module re-seated in a copied index graph. When detached, global lookup still returns the old muzzle; the mounted-hull relationship correctly rejects it while the permanent mount marker survives. Asset hierarchy is sufficient to distinguish the states without baking duplicates, but only if gameplay's mounted-module state gates the effect. Don't use the permanent mount marker or hull fallback to authorize it. That is an integration predicate, not evidence the game currently meets it.

Next authorized gameplay test should hold the control across detachment and replacement while checking no effect/recoil originates from the disowned part. This fixture is static GLB ownership proof only, not a replacement payload, live-play, collision or animation test. Reproduce with `python3 custody.py bramble-markers.glb`.
