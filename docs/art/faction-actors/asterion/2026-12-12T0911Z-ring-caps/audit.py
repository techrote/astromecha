import bmesh,bpy as b,json
from pathlib import Path
s=b.context.scene
rows=[]
def topology(o):
 m=bmesh.new();m.from_mesh(o.data)
 r={'vertices':len(m.verts),'faces':len(m.faces),'boundary':sum(e.is_boundary for e in m.edges),'nonmanifold':sum(not e.is_manifold for e in m.edges),'signed_m3':round(m.calc_volume(signed=True)*o.matrix_world.to_3x3().determinant(),8)}
 m.free()
 return r
a=b.data.objects['ActorRoot'];carrier=b.data.objects['RingCarrier'];assert carrier.parent==a
for i in range(1,5):
 r=b.data.objects[f'Detach_RingArc_{i:02}']; parts=list(r.children_recursive); assert r.parent==carrier
 key=[x for x in parts if x.name.startswith(('Closed ivory ring segment','Cap of separable ring root'))];assert len(key)==3
 items=[{'name':x.name,**topology(x)} for x in key]
 assert all(r['boundary']==0 and r['nonmanifold']==0 and abs(r['signed_m3'])>.000001 for r in items)
 # remove from visual descendant map without editing artist data.
 dr=set(parts+[r]);assert len(dr)==19 and not any(x.name.startswith('Closed ivory ring segment') and x not in parts for x in dr)
 remain=set(carrier.children_recursive)-dr
 assert sum(x.name.startswith('Detach_RingArc_') for x in remain)==3
 rows.append({'root':r.name,'removed_nodes':len(dr),'retained_under_carrier':len(remain),'caps_and_shell':items})
 # negative: whole carrier as the removal root wrongly loses all four separate arcs.
 assert sum(x.name.startswith('Detach_RingArc_') for x in carrier.children_recursive)==4
 # negative: Delete one shell face in memory, exposing boundary edges.
 m=bmesh.new();m.from_mesh(key[0].data);m.faces.ensure_lookup_table()
 bmesh.ops.delete(m,geom=[m.faces[0]],context='FACES_ONLY');assert any(e.is_boundary for e in m.edges);m.free()
Path('topology.json').write_text(json.dumps({'arcs':rows,'shell_and_cap_manifold':12,'erased_face_controls_detected':4,'wrong_carrier_root_prohibited':True},indent=2)+'\n')
print('PASS 12 shell/cap meshes; 4 arc custody checks; 4 erased-face controls')
