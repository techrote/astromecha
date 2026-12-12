# AC-74 Pathfinder · collar proportions and cab mass

**Editable visual draft. Do not promote as a runtime actor.** From the exact [10:45 rebody](https://github.com/techrote/astromecha/blob/bad031a7658b2405e5182e18bd43814ae16f2b27/art/actors/asterion/2026-12-12T1045Z-asterion-concept-fidelity-01/asterion-fidelity.blend), blob `60f0384baf18b86dc44424ee8f84776dedbc201a`. Original geometry only; private reference sheet not embedded.

This increment redresses the draft toward the concept side/hero silhouette: the aft ring remains distinctive without dominating the cab. Its outer side-view mesh span drops from 3.8944 to 3.1932 Blender metres, with axial extent fixed. Smaller ring yokes, darker flank heat housings, and teal inset optics make the utilitarian volumes easier to read. The ring components remain grouped under their existing detach pivots; parent file and prior deliverables are unchanged. No adjustments to mass or physics.

**Checks:** Blender 4.3.2 reopened with four ring roots and no external file images. Across frames 1, 24, 48, 72 and 96, world matrices of all 183 parent actor nodes match exactly. Thirteen actions remain. The edit changes 72 ring and eight carrier meshes in local coordinates and adds 26 parts to the pressure spine. Original/candidate ring geometry are watertight only where already authored and verified; no new aggregate watertightness claim.

**Arc 01 remains blocked at release.** On matched 25 mm samples along +X/+Z, rest contacts fell 10 → 6 and last sampled overlap moved from 0.225 m to 0.175 m. One retained carrier stop still catches the ivory ring segment. Inward adverse control found 27 pairs in both cases. Nineteen parked pitch positions from −9° to +9° remained clear. This is a discrete triangle-surface witness; next isolate the carrier stop as a keeper and test a release step before the outward path. Do not promote this as contact physics, gameplay, all-part detachment or GLB acceptance.

[Editable Blender file](pathfinder-collar-refine.blend) · [hero](hero.png) · [front](front.png) · [side](side.png). Artwork visual check only; long-range/player-camera silhouette still needs a separate pass. [Generation](refine.py), [matrix and ring receipt](refine-receipt.json), [reopen](reopen.log), [audit](audit_refine.py), [control contacts](arc-control.json), [candidate contacts](arc-candidate.json).

- pathfinder-collar-refine.blend · blob `b2c28dcc47abb2a04c8fb96ef4e43ab070101e53`
- hero.png · blob `a202e6a53bc857e55d08d031b4d40e992a5027e1`
- front.png · blob `345a59ea035eda2e132534b6617353bd315c17dc`
- side.png · blob `9491da56fbcb7ce201a5a4fa37d63765a89c942d`
