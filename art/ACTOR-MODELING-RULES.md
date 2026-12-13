# ASTROMECHA actor modeling rule: no curves

For new ASTROMECHA models and geometry revisions, build the silhouette and details from straight edges and flat faces. Use boxes, wedges, tapered polygon sections, and planar armour plates. Single flat chamfers are allowed. No fillets, multi-segment bevels, curved surfaces, rounded silhouettes, smoothing or subdivision/sculpting that turns a hard edge into a curve.

If a concept shows a round part, translate it into a deliberately faceted solid with a polygonal outline and flat sides rather than hiding curvature in smoothing. Preserve the part's proportions, function in the rig, and the negative space around it. Keep trim and panel breaks purposeful. Don't bake loose floating debris into the actor mesh; if desired later, treat it as a separate particle or sprite effect.

This is a geometry rule, not a requirement to use rectangular boxes exclusively. Check the front, side and rear silhouettes before adding detail. Keep authored 3D geometry separate from runtime VFX and do not imply gameplay readiness from a Blender render alone.
