import bpy as b,itertools,json,math
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene;s.frame_set(1);M=b.data.objects
spec=[('RingCarrier',0,9),('L_ThrusterYaw',2,13),('L_ThrusterPitch',0,8),('R_ThrusterYaw',2,13),('R_ThrusterPitch',0,8)]
for n,ax,q in spec:M[n].animation_data_clear()
shells=[o for o in s.objects if o.name.startswith(('Closed ivory ring segment','Exterior ochre ring abrasion rail','Front pale marbled rim rail','Inset graphite conduit'))]
bells=[o for o in s.objects if o.name.startswith('Ochre bell shell with open throat')]
assert len(shells)==16 and len(bells)==2
def tree(o,dg):
 e=o.evaluated_get(dg);m=e.to_mesh()
 T=BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[tuple(p.vertices) for p in m.polygons])
 e.to_mesh_clear();return T
over=[];hits={};count=0
for pattern in itertools.product((-1,0,1),repeat=len(spec)):
 for (n,ax,q),am in zip(spec,pattern):M[n].rotation_euler[ax]=math.radians(q*am)
 b.context.view_layer.update(); dg=b.context.evaluated_depsgraph_get();ss=[(o.name,tree(o,dg)) for o in shells];bb=[(o.name,tree(o,dg)) for o in bells]
 for (n,t),(nn,tt) in itertools.product(ss,bb):
  h=len(t.overlap(tt));count+=1
  if h:
   hits[n+' / '+nn]=hits.get(n+' / '+nn,0)+1
   if len(over)<60:over.append([pattern,n,nn,h])
# overlap negative control gets an almost-coincident nozzle shifted into the same shell surface
d=b.context.evaluated_depsgraph_get();e=bells[0].evaluated_get(d);m=e.to_mesh()
from mathutils import Vector
P=[e.matrix_world@v.co for v in m.vertices];F=[tuple(p.vertices) for p in m.polygons]
t0=BVHTree.FromPolygons(P,F);t1=BVHTree.FromPolygons([v+Vector((0,.005,0)) for v in P],F)
assert len(t0.overlap(t1))>0; e.to_mesh_clear()
r=dict(poses=3**5, comparisons=count, shell_parts=len(shells),nozzle_parts=len(bells),range_degrees=[(n,k,q) for n,k,q in spec],counts_by_pair=hits,first_overlaps=over)
Path('sweep.json').write_text(json.dumps(r,indent=2)+'\n')
print('GEOMETRIC PAIR TESTS',count,'positive couples:',hits)
# One review pose, not a clip or a game configuration.
for (n,ax,q),am in zip(spec,(-1,1,-1,-1,1)):M[n].rotation_euler[ax]=math.radians(q*am)
b.context.view_layer.update()
cams=[o for o in s.objects if o.type=='CAMERA']
s.camera=next((o for o in cams if 'rear' in o.name.lower()),s.camera)
s.cycles.samples=30;s.cycles.use_denoising=False;s.render.filepath=str(Path('mixed-pose.png').resolve());b.ops.render.render(write_still=True)
