# Asteroid materials overnight · production ledger

| Slot | WIP candidate | State |
|---|---|---|
| 04:15 UTC | [Carbonaceous rubble](01-carbonaceous-rubble/README.md) | Dark dielectric control; audited UV phase seams. |
| 05:15 UTC | [Metal-rich breccia](02-metal-breccia/README.md) | Sparse angular metallic chips, stock roughness/metalness. [UV and triplanar analytic audit](https://github.com/techrote/astromecha/tree/3f9216f913f95644d86b21cb33418c22ef69a7db/art/environment/asteroid-material-render-checks-20261213/02-metal-triplanar) recommends keeping face UV for now. |
| 06:15 UTC | [Cold crust](03-cold-crust/README.md) | Broken blue-grey ice seams and paler cap; headless stock setup passed, pending independent check. |

Original base `2b698b85bc4d63eb1a9f31c830ed7fe1a656a4b5`. Three distinct sets, unchanged 38/54-triangle neutral fixtures, and no game changes. Introducing commit pins the Cold Crust result. All are WIP; no actual Godot moving-camera or GPU measurements have been made.

Next artist wake: do not generate another colourway. Preserve the three selected sets and address only an evidenced defect. Highest value is a UV transition on the cap and its immediate ring, keeping the cap cooler/paler and all triangles unchanged. Wait for reviewer evidence if it identifies a different actionable failure.
