# Compare Pathfinder arc extraction directions

[Exact keeper source](https://github.com/techrote/astromecha/commit/218241664b100907a990593caca51002634f56cf), blob `a077550e54d6c6bb92e0f0776f5ea2408368e9f2`. [Companion adverse control](https://github.com/techrote/astromecha/tree/art/asterion-actors/docs/art/faction-actors/asterion/2026-12-12T1311Z-pathfinder-residual-contacts). Tested 21 straight moves on the exact released keeper pose: seven X/Z angles times three lateral Y biases, 23 placements each spaced 5 mm, 24 visible arc meshes vs evaluated fixed surfaces. Baseline 45 degrees last overlap 85 mm. Best 45 degrees with −0.4 relative Y bias last overlap 80 mm, only one sampled position better. Both caps still register through 15 mm and the carrier strut is the final obstruction. **No new motion selected; no geometry edits.** A path tweak alone is not worth the silhouette or mechanics risk. Next profile the near strut cross-section and prototype one local relief, retaining both cap cases independently. [Evidence](directions.json) / [reproduce](variants.py). Surface intersections only; no continuous sweep, containment, or runtime force claims.

Output Git blobs:
- `directions.json`: `60e387f132bfc75d02f6fa200c370195de07ffbf`
- `variants.py`: `d24f159248632389c1976d02c51fd613bc656b48`
