import bpy as b,sys,json
from pathlib import Path
from mathutils import Matrix, Vector
s=b.context.scene; root=b.data.objects['Detach_Cluster_02']; mode=sys.argv[-1]
markers={o.name:o for o in root.children_recursive if o.type=='EMPTY'}
geom=[o for o in root.children_recursive if o.type=='MESH']
res={}
for f in (1,8,17,31,45,59):
 s.frame_set(f); b.context.view_layer.update()
 res[str(f)]={'markers':{n:[list(row) for row in o.matrix_world] for n,o in markers.items()},'hull':[list(q) for q in root.matrix_world]}
def coords():
 dg=b.context.evaluated_depsgraph_get(); out=[]
 for o in geom:
  e=o.evaluated_get(dg); m=e.to_mesh()
  for v in m.vertices:out.append(list(e.matrix_world@v.co))
  e.to_mesh_clear()
 return out
s.frame_set(31);b.context.view_layer.update();parent=root.parent; steady=root.matrix_world.copy()
p=coords(); root.parent=None;root.matrix_world=steady;b.context.view_layer.update()
released=coords()
err=max((Vector(a)-Vector(c)).length for a,c in zip(p,released))
assert err<1e-6 and parent!=None
floatstep=Vector((.127,-.063,.219));root.location+=floatstep;b.context.view_layer.update()
moved=coords()
moveerr=max((Vector(c)-Vector(a)-floatstep).length for a,c in zip(released,moved))
assert moveerr<2e-6,moveerr
assert len(geom)==len([o for o in root.children_recursive if o.type=='MESH'])
Path(mode+'.json').write_text(json.dumps(dict(samples=res,mesh_nodes=len(geom),vertex_count=len(p),reattachment_loss_m=err,translation_error_m=moveerr,retained_parent=parent.name),indent=2)+'\n')
