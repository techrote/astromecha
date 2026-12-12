# AC-74 Pathfinder · separate Arc 01 keeper release

Editable experimental service fixture from [collar candidate fcd85db](https://github.com/techrote/astromecha/commit/fcd85db2ef4ed43c39c48f8d0f5879e37e9762b2), source blob `b2c28dcc47abb2a04c8fb96ef4e43ab070101e53`. Preserve the visible locked pose and all 13 actions; put the existing machined stop under a separate, named service pivot. No game or physics changes.

[Coarse comparison](keeper-axis-audit.json): retraction on +Y by 100 mm removes keeper/rim interference with no new keeper-contact names in the coarse endpoints. [Fine two-stage audit](keeper-stage.json): at rest, 21 samples at 5 mm spacing across that keeper stroke add no new intersecting mesh names; the original keeper/strut overlap remains. Then sample 251 Arc 01 translations along +X/+Z up to 1.25 m with the keeper retracted: last sampled surface contact at 85 mm, none at or beyond 100 mm. The locked candidate's earlier 25 mm sweep still had contact at 175 mm. Inward negative control remains adverse (24 pairs).

**HOLD:** Ring is still not clear at the start of the outward move. Carrier strut and adjacent seam retention remain to be reviewed. These are sampled triangle surface overlaps, not containment, swept-volume collision, gameplay or safe release qualification. This pivot records the local rest/release coordinates without silently altering the existing action set. Reopened the native file and verified the keeper hierarchy and 13 actions.

[Editable Blender](pathfinder-keeper-draft.blend), SHA-256 `a902e8a5e060517b1c6d8cdce98a4534ed1d468e18558a80e12c694e296cdac3`. Reproduce in Blender 4.3.2 using [keeper_axis.py](keeper_axis.py) and [keeper_stage.py](keeper_stage.py) beside the exact donor.

Output blobs:
- `pathfinder-keeper-draft.blend`: `a077550e54d6c6bb92e0f0776f5ea2408368e9f2`
- `keeper_axis.py`: `3c7787566c024ff5cdb723762a40dfb33bd4e763`
- `keeper-axis-audit.json`: `0023b88c7a4f7b7558bf0ab00d2c40c011a8adcf`
- `keeper_stage.py`: `f22ff4c4b7ac3e4081313092785218c3c1f33518`
- `keeper-stage.json`: `72a6c80c3c495164d58cda919e63e15dc868770c`
