# Covenant · imported clips own more tracks than they move

Exact [material fallback](https://github.com/techrote/astromecha/commit/8990ca57b8ac2462687bb90898b1d6d426ebe5bb) blob `1e2deb6a99cf8482325206f2d9eb19ce6b33f325`, after [sampled pose preservation](https://github.com/techrote/astromecha/commit/061507ab91947fd9b42973fcb1db08f851223aa4). Fresh Godot 4.7.2 Compatibility import; use the [common independent probe](https://github.com/techrote/astromecha/commit/e6163a26bb209592b47965fc0f46fa80da6385b4) to examine enabled property/track type and distinct key values. All 18 track paths per clip resolve. **153/153 clip pairs share all 18 written rotation tracks**, but no pair shares a varying track. Independent primitives therefore exist, but each standalone preview owns the others' constant rest keys. Do not assume direct clip blending preserves simultaneous inputs. Pressing an independent nozzle and open hatch is a useful negative control for the unfiltered export.

Next test a filtered combination in a scratch scene, two simultaneous tracked joints and an unchanged unrelated witness. No blending, game state, mesh or source edited here. [Probe](ownership.gd) · [engine output](ownership.log).

- `ownership.gd`: `a6216e1a6af88546fe41328d2fe6ca29b49d3061`
- `ownership.log`: `60f741e5fb08250cd863d5015b4ce0183a6af9c3`
