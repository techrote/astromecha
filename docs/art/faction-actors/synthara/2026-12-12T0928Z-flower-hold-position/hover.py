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
flower_root=M['Detach_dorsal_flower']; flower=[o for o in flower_root.children_recursive if o.type=='MESH']
names={o.name for o in flower}; assert len(names)==16
fixed=[(n,t) for n,t in Q if n not in names]
F={o.name:get(o,b.context.evaluated_depsgraph_get()) for o in flower}
seat={k:BVHTree.FromPolygons(*v) for k,v in tm.items()}
def move(paths):
 states=[]
 for p in paths:
  hits=set()
  for k,(vs,faces) in F.items():
   t=BVHTree.FromPolygons([v+p for v in vs],faces)
   for n,obs in [*fixed,*seat.items()]:
    if t.overlap(obs):hits.add((k,n))
  states.append(hits)
 return states
lift=[Vector((0,0,i*.02)) for i in range(81)]
state=move(lift); base_pairs=state[0]
park_options=[]
for dy in (-.60,.60):
 for dz in (1.20,1.60,2.00,2.40):
  position=Vector((0,dy,dz))
  track=[Vector((0,0,dz)).lerp(position,i/30) for i in range(31)]
  steps=move(track)
  fobs=[(k,BVHTree.FromPolygons([v+position for v in vs],faces)) for k,(vs,faces) in F.items()]
  recipe=[Vector((0,0,0)),Vector((0,-.32,.39)),Vector((0,-.32,1.65))]
  hits=0
  for start,end in zip(recipe,recipe[1:]):
   nn=math.ceil((end-start).length/.018)
   for i in range(nn+1):
    off=start.lerp(end,i/nn)
    for k,(vs,faces) in tm.items():
     T=BVHTree.FromPolygons([v+off for v in vs],faces)
     hits+=sum(bool(T.overlap(o)) for _,o in fobs)
  park_options.append({'park_m':list(position),'move_track_max_pairs':max(map(len,steps)),'cassette_park_overlap_events':hits})
new=sorted({i for s in state for i in s}-base_pairs)
last=max(i for i,x in enumerate(state) if x)
r={'flower_meshes':len(F),'fixed_obstacles':len(fixed),'seated_alt_cassette_parts':len(seat),'lift_step_m':.02,'seated_pairs':sorted(base_pairs),'new_lift_pairs':new,'last_lift_hit_z_m':float(lift[last].z),'park_options':park_options}
print(r);Path('hover.json').write_text(json.dumps(r,indent=2)+'\n')
