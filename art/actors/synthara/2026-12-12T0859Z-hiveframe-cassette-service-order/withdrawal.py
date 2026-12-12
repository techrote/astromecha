import bpy as b,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene;M=b.data.objects
s.frame_set(45);b.context.view_layer.update()
hub=M['Mount_bioreactor'];sp=M['ServiceCassetteRoot']
base=hub.matrix_world.translation.copy()
alt=sp.users_collection[0]; alt.hide_render=False
full=M['Detach_growth_cassette']
for o in [full,*full.children_recursive]:o.hide_render=True
moving=[o for o in sp.children_recursive if o.type=='MESH']
stops=[o for term in ['Detach_L_ceramic_petals','Detach_R_ceramic_petals','Detach_dorsal_flower'] for o in M[term].children_recursive if o.type=='MESH']
stops += [M[n] for n in ['Glazed dark teal canopy','Sensor cab crown','Instrument window','Capped axial hull','Capped forward pressure cabin']]
def get(o,dg):
 e=o.evaluated_get(dg);me=e.to_mesh()
 vs=[e.matrix_world@v.co for v in me.vertices];faces=[tuple(x.vertices) for x in me.polygons];e.to_mesh_clear();return vs,faces
def tree(o,dg):return BVHTree.FromPolygons(*get(o,dg))
dg=b.context.evaluated_depsgraph_get()
for o in moving: assert not o.hide_render
Q=[(o.name,tree(o,dg)) for o in stops]; sp.location=base;b.context.view_layer.update()
tm={o.name:get(o,b.context.evaluated_depsgraph_get()) for o in moving}
def test(v):
 hit=[]
 for name,(pts,F) in tm.items():
  T=BVHTree.FromPolygons([z+v for z in pts],F)
  for n,q in Q:
   a=len(T.overlap(q))
   if a:hit.append((name,n,a))
 return hit
if test(Vector((0,0,0))):print('seat overlaps',test(Vector((0,0,0))))
def sample(points):
 hit=[]
 for A,B in zip(points,points[1:]):
  n=int(math.ceil((B-A).length/.018))
  for k in range(1,n+1):
   v=A.lerp(B,k/n)
   hit+=test(v)
 return hit
opts={}
for sign in (-1,1):
 for shift in (.32,.46,.60):
  path=[Vector((0,0,0)),Vector((0,sign*shift,.39)),Vector((0,sign*shift,1.65))]
  hits=sample(path)
  opts[(sign,shift)]=(path,hits)
best=min(opts,key=lambda x:len(opts[x][1]))
path,hits=opts[best]
baseline=sample([Vector((0,0,0)),Vector((0,0,1.65))])
out=dict(samples_by_path={str(k):len(v[1]) for k,v in opts.items()},best_offset_m=[list(v) for v in path],obstacle_mesh_count=len(Q),cassette_mesh_count=len(tm),vertical_control_overlap_events=len(baseline),selected_overlap_events=len(hits),first_vertical_touch=baseline[:3],selected_events=hits[:3],seated_against_tested_mesh_clear=not bool(test(Vector((0,0,0)))))
# Removable dorsal flower is a separate authored module, so test removal first.
flower=[M['Detach_dorsal_flower'],*M['Detach_dorsal_flower'].children_recursive]
excluded={o.name for o in flower}
Q=[(n,t) for n,t in Q if n not in excluded]
removed=[]
for k,(v,_) in opts.items():removed.append((k,v,sample(v)))
free=min(removed,key=lambda i:len(i[2]))
out.update(flower_removed_obstacle_meshes=len(Q),flower_removed_overlap_events={str(k):len(h) for k,v,h in removed},flower_removed_initial_mesh_clear=not bool(test(Vector((0,0,0)))),best_service_path_m=[list(v) for v in free[1]])
assert len(baseline)>0 and len(free[2])==0
for o in flower:o.hide_render=True
path=free[1]
Path('path.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
# Preview the same core and pose with the isolated cassette at the selected open path endpoint.
sp.location=base+path[-1]
s.cycles.samples=34;s.cycles.use_denoising=False
s.camera=M['Bell and exposed lattice'];s.camera.data.ortho_scale=9.4
s.render.filepath=str(Path('cassette-service-preview.png').resolve());b.ops.render.render(write_still=True)
