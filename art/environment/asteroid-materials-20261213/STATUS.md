# Asteroid materials overnight · production ledger

| Slot | WIP candidate | State |
|---|---|---|
| 04:15 UTC | [Carbonaceous rubble](01-carbonaceous-rubble/README.md) | Dark dielectric control; audited UV phase seams. |
| 05:15 UTC | [Metal-rich breccia](02-metal-breccia/README.md) | Sparse angular metallic chips, stock roughness/metalness. [UV and triplanar analytic audit](https://github.com/techrote/astromecha/tree/3f9216f913f95644d86b21cb33418c22ef69a7db/art/environment/asteroid-material-render-checks-20261213/02-metal-triplanar) recommends keeping face UV for now. |
| 06:15 UTC | [Cold crust](03-cold-crust/README.md) | Broken blue-grey ice seams and paler cap; headless stock setup passed, pending independent check. |

Original base `2b698b85bc4d63eb1a9f31c830ed7fe1a656a4b5`. Three distinct sets, unchanged 38/54-triangle neutral fixtures, and no game changes. Introducing commit pins the Cold Crust result. All are WIP; no actual Godot moving-camera or GPU measurements have been made.

**07:15 UTC:** [Local cold-rim unfold](04-cold-rim-unfold/README.md) repaired all UV winding flips, but increased adjacent edge p95 from 19.16 to 36.98. HOLD; no material changed or fourth texture set produced. Retain stock and let the reviewer independently inspect this tradeoff before a bounded island-level stitch.

**08:15 UTC:** [Connected one-hop stitch](05-cold-connected-stitch/README.md) tested 120 combinations on the same 54-triangle fixture. Eight stayed within the UV area gate, none preserved the exterior seam baseline. HOLD both UV variants; retain the stock three-material shortlist for eventual game-camera flight testing. Independent readback of this final seam trial next. No new maps, gameplay or gallery changes.
