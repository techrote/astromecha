# ASTROMECHA common chassis 01 · WIP

One unskinned modular hard-surface skeleton for the Nyxara Viper, Synthswarm Dronebinder and Kaelin Sentinel. The low pointed keel, short wide shoulder spacing, open canopy bay, paired belly mounts, twin aft sockets and canted lower fin spars belong to the frame. The faction shells don't.

## Attach kits without editing the core

| Kit | Shared anchors | Intended envelope |
| --- | --- | --- |
| Nyxara Viper | Prow Cassette, Dorsal Shell, left/right Armour Rails | Thin canopy and slim outer shoulders; retain visible gaps around both lift pods. |
| Synthswarm Dronebinder | Armour Rails, Utility Sockets, Aft Drive Bridge | Build outward with clustered flat tiles; hold optional swarm sprites/particles outside the chassis asset. |
| Kaelin Sentinel | Armour Rails, Lift Pods, Dorsal Shell | Long heavy side plates and broader lift housings on the same attach planes. |

The kit names describe anchor groupings, not finished shells. For each side, the yaw pivot carries its own armour, utility, aft, fin and lift mounts. Named nodes and rest coordinates are in hardpoints.json. Authoring axes: nose along Blender -Y, +Z up, port/left on -X. GLB Y-up export maps the nose to +Z; orient the actor root for the gameplay camera as needed. Distances are provisional modeling units, not a confirmed game scale.

Only planar wedges, boxes, and straight single chamfers. No subdivision, smoothing, sculpting or loose debris. The export has 2,680 triangles across 19 rigid mesh sections. Blender includes the editable geometry and a joint demonstration. Godot fixture checks imported the GLB, attached and detached all three temporary mount groups without moving them, and confirmed one nacelle can pivot without moving the opposite pod. No clearance, collision or gameplay qualification is claimed.

Run the fixture check from the unpacked directory:
`godot --headless --path "$PWD/godot" -s res://verify.gd -- "$PWD/ASTROMECHA-Shared-Chassis.glb"`
