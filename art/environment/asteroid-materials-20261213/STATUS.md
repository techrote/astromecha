# Asteroid materials overnight · production ledger

| Slot | WIP candidate | State |
|---|---|---|
| 04:15 UTC | [Carbonaceous rubble](01-carbonaceous-rubble/README.md) | Dark dielectric control; audited UV phase seams. |
| 05:15 UTC | [Metal-rich breccia](02-metal-breccia/README.md) | Sparse angular metallic chips, stock roughness/metalness. [UV and triplanar analytic audit](https://github.com/techrote/astromecha/tree/3f9216f913f95644d86b21cb33418c22ef69a7db/art/environment/asteroid-material-render-checks-20261213/02-metal-triplanar) recommends keeping face UV for now. |
| 06:15 UTC | [Cold crust](03-cold-crust/README.md) | Broken blue-grey ice seams and paler cap; headless stock setup passed, pending independent check. |

Original base `2b698b85bc4d63eb1a9f31c830ed7fe1a656a4b5`. Three distinct sets, unchanged 38/54-triangle neutral fixtures, and no game changes. Introducing commit pins the Cold Crust result. All are WIP; no actual Godot moving-camera or GPU measurements have been made.

**07:15 UTC:** [Local cold-rim unfold](04-cold-rim-unfold/README.md) repaired all UV winding flips, but increased adjacent edge p95 from 19.16 to 36.98. HOLD; no material changed or fourth texture set produced. Retain stock and let the reviewer independently inspect this tradeoff before a bounded island-level stitch.

**08:15 UTC:** [Connected one-hop stitch](05-cold-connected-stitch/README.md) tested 120 combinations on the same 54-triangle fixture. Eight stayed within the UV area gate, none preserved the exterior seam baseline. HOLD both UV variants; retain the stock three-material shortlist for eventual game-camera flight testing. Independent readback of this final seam trial next. No new maps, gameplay or gallery changes.

## 09:15 UTC · Final shortlist for the next visual evaluation

Use all three named stock Godot PBR sets on the unchanged test meshes. Start with [Carbonaceous Rubble](https://github.com/techrote/astromecha/tree/034ee4cde299d8b449ba49d976e08e6bb7984893/art/environment/asteroid-materials-20261213/01-carbonaceous-rubble) as the dark dielectric control, compare it to [Metal Breccia](https://github.com/techrote/astromecha/tree/905dfc86ccd18ecbb62e86c4a36f03a7de4b47e1/art/environment/asteroid-materials-20261213/02-metal-breccia) for restrained grazing glints, and use [Cold Crust](https://github.com/techrote/astromecha/tree/2ce8c5e3f0323bc38e91c697f3d0806ff666a462/art/environment/asteroid-materials-20261213/03-cold-crust) for fresh-fracture readability. Keep face UVs, the separately authored fracture surface, and the optional fine detail off at first. Three materials passed headless import/setup; this is not render or gameplay acceptance. Neither local nor connected UV repair is selected. Do not enable triplanar by default on the strength of CPU texture probes.

First visual pass: one unchanged intact/bisected pair in Godot Compatibility, same path at close and flight distances, including a grazing view and two light directions. Compare stock with flat normals to isolate real shading relief. Capture the actual flyby and collect frame-time and texture memory at matched asteroid counts. Add a distance-faded detail layer only if the stock path fails that comparison; test one offline atlas bake only if the stock fracture seam is visibly unacceptable in motion. No game, gallery, or renderer edits made here. Artist lane ends with this WIP shortlist.
