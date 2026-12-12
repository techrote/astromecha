# AC-74 Pathfinder: rest-to-release keeper sweep

**Hold keeper stroke; retain the separate arc-exit pass.** Independently tested [the pinned strut-relief donor](https://github.com/techrote/astromecha/commit/ff56e4930e9b2ff111d536191b31ad08ec304349), native blend blob `bde51f6ebc2d29483fb5c109a1f2acba5626eb9f`. The fixed-release-position arc result is not invalidated by this test.

Blender 4.3.2, frame 1: move the visible keeper subtree along the authored local rest→release vector, with the ivory arc seated. The only visible moving mesh is Carrier machined stop. World stroke ≈100 mm. Test 241 samples against 324 fixed visible meshes, conservatively filtered by world swept AABB to four candidates. Evaluated triangle-surface overlap, not physics, clearance sign, continuous sweep, or verification of fully contained volume.

| Fixed named mesh | Contact samples | Last sample |
|---|---:|---:|
| Closed ivory ring segment | 121 | 50.00 mm |
| Front pale marbled rim rail | 202 | 83.75 mm |
| Independent carrier strut | 241 | 100.00 mm |
| Exterior ochre ring abrasion rail | 0 | none |

The strut is recorded as an intentional fixed mate in the artist handoff; this audit does not declare it accidental binding. The seated arc segment and pale rail contact, however, persist well past initial rest. Next isolate which facing triangles constitute locking engagement and screen an out-and-slide keeper path with stop/strut mate retained; do not cut the visual arc just to zero the table. [Script](sweep.py), [per-pose evidence](keeper-sweep.json). No edits to actor, game, or main.
