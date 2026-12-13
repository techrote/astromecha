"""Rebuild with Blender 4.3+: blender -b -t 8 --python build.py -- /path/to/shared-chassis"""
from pathlib import Path
import bpy, sys, json, math, hashlib, bmesh
from mathutils import Vector as V
from collections import defaultdict, Counter
OUT=Path(__file__).resolve().parent
BASE=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else OUT.parent/'shared-astro-chassis'
P=json.loads((BASE/'hardpoints.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
coll=bpy.data.collections.new('SX Sigma Dronebinder | removable shell');scene.collection.children.link(coll)
root=bpy.data.objects.new('Dronebinder_Shell',None);coll.objects.link(root);root.empty_display_size=.18
root['forward']='Blender -Y; glTF +Z'; root['geometry']='flat facet only'; root['faction']='Synthswarm Collective'
def material(n,c,metal,rough,emi=0):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1);m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF')
 for k,v in {'Base Color':(*c,1),'Metallic':metal,'Roughness':rough,'Emission Color':(*c,1),'Emission Strength':emi}.items():b.inputs[k].default_value=v
 return m
mats=[material('SX | pitch graphite',(.031,.037,.049),.52,.45),material('SX | basalt tile',(.061,.074,.089),.54,.43),material('SX | slate strike planes',(.253,.267,.29),.74,.32),material('SX | recess',(.010,.017,.018),.27,.51),material('SX | acidic lime',(.39,.95,.018),.18,.27,3.2),material('SX | olive valves',(.084,.117,.044),.43,.36),material('SX | ghost-lime glass',(.043,.125,.018),.5,.35,.33),material('SX | dark nickel hardware',(.118,.131,.14),.72,.33)]
G=defaultdict(lambda:[[],[],[]])
def geom(a,verts,faces,mi):
 g=G[a];b=len(g[0]);g[0].extend(V(v) for v in verts);g[1].extend(tuple(b+j for j in f) for f in faces);g[2].extend([mi]*len(faces) if isinstance(mi,int) else mi)
def section(a, rings, mi, bezel=None):
 N=len(rings[0]);n=len(rings)
 faces=[tuple(reversed(range(N)))];ids=[mi]
 for z in range(n-1):
  for j in range(N):
   k=(j+1)%N;faces.append((z*N+j,z*N+k,(z+1)*N+k,(z+1)*N+j));ids.append(bezel if bezel is not None and z==n-2 else mi)
 faces.append(tuple(range((n-1)*N,n*N)));ids.append(mi)
 geom(a,[v for r in rings for v in r],faces,ids)
def tile(a,x,y,z,rx,ry,h,mi,phase=0,n=6,slope=0):
 rings=[]
 for lev,k in [(0,.95),(.25,1),(1,.81)]:
  rings.append([(x+rx*k*math.cos(phase+j*math.tau/n),y+ry*k*math.sin(phase+j*math.tau/n),z+h*lev+slope*ry*k*math.sin(phase+j*math.tau/n)) for j in range(n)])
 section(a,rings,mi,0 if mi!=0 else 1)
def prism(a,poly,delta,mi,edge=None):
 section(a,[poly,[V(v)+V(delta) for v in poly]],mi,edge)
def box(a,x,y,z,wx,wy,wz,mi):
 b=min(wx,wy)*.16
 p=[(-wx/2+b,-wy/2),(wx/2-b,-wy/2),(wx/2,-wy/2+b),(wx/2,wy/2-b),(wx/2-b,wy/2),(-wx/2+b,wy/2),(-wx/2,wy/2-b),(-wx/2,-wy/2+b)]
 section(a,[[(x+u*k,y+v*k,z+wz*t) for u,v in p] for t,k in [(-.50,.84),(-.31,1),(.34,1),(.50,.88)]],mi,0 if mi!=0 else 1)
def beam(a,A,B,w,h,mi):
 A=V(A);B=V(B);k=(B-A).normalized();ref=V((0,0,1)) if abs(k.z)<.86 else V((0,1,0));u=k.cross(ref).normalized()*w;v=k.cross(u).normalized()*h
 section(a,[[p+sx*u+sy*v for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]] for p in [A,B]],mi)
def loft_y(a,R,mi,bz=None):
 rings=[]
 for y,w,z,h in R:
  points=[(-.68*w,z-h),(+.68*w,z-h),(w,z-.54*h),(w,z+.45*h),(.70*w,z+h),(-.70*w,z+h),(-w,z+.45*h),(-w,z-.54*h)]
  rings.append([(x,y,q) for x,q in points])
 section(a,rings,mi,bz)
def ring(a,axis,c,ro,ri,z0,z1,mi,n=8,phase=0,arc=None):
 # Closed planar polygon annulus with independent inner/outer walls; intentional flat facet normals.
 c=V(c);d=V(axis).normalized();ref=V((0,0,1)) if abs(d.z)<.85 else V((1,0,0));u=d.cross(ref).normalized();v=d.cross(u)
 verts=[]
 for z,r in [(z0,ro),(z1,ro),(z1,ri),(z0,ri)]:
  verts.extend([c+d*z+r*(math.cos(phase+j*math.tau/n)*u+math.sin(phase+j*math.tau/n)*v) for j in range(n)])
 faces=[]
 for j in range(n) if arc is None else arc:
  k=(j+1)%n
  for r in range(4):
   s=(r+1)%4;faces.append((r*n+j,r*n+k,s*n+k,s*n+j))
 if arc is not None:
  j=arc[0];k=(arc[-1]+1)%n
  faces.extend([tuple(i*n+j for i in range(4)),tuple(i*n+k for i in reversed(range(4)))])
 geom(a,verts,faces,mi)
def solid(a,axis,c,r,z0,z1,mi,n=8):
 c=V(c);d=V(axis).normalized();ref=V((0,0,1)) if abs(d.z)<.85 else V((1,0,0));u=d.cross(ref).normalized();v=d.cross(u)
 section(a,[[c+d*z+r*(math.cos(j*math.tau/n)*u+math.sin(j*math.tau/n)*v) for j in range(n)] for z in (z0,z1)],mi)
# Down-angled chisel beak. Paired split plate edges read as a crystalline wedge, not a cockpit.
A='Prow_Cassette'
loft_y(A,[(-4.23,.048,.115,.052),(-3.72,.29,.245,.139),(-2.74,.66,.51,.253),(-1.79,.91,.78,.302),(-1.39,1.02,.835,.264)],0,1)
for s in [-1,1]:
 prism(A,[(s*.05,-4.13,.155),(s*.34,-3.39,.54),(s*.78,-2.11,.932),(s*.53,-1.48,1.117),(s*.12,-1.70,1.123),(s*.21,-2.65,.69)],(0,0,-.108),2,1)
 prism(A,[(s*.19,-3.98,.142),(s*.59,-2.88,.319),(s*.97,-1.86,.68),(s*.78,-1.53,.46),(s*.41,-2.5,.14)],(s*.025,0,-.142),1)
 beam(A,(s*.10,-4.18,.077),(s*.47,-2.87,.053),.054,.052,0)
 beam(A,(s*.22,-3.9,.16),(s*.30,-3.61,.208),.034,.031,4)
 beam(A,(s*.43,-3.22,.35),(s*.49,-3.03,.403),.021,.018,5)
B='Dorsal_Shell'
loft_y(B,[(-1.62,.81,.82,.31),(-.76,1.23,1.00,.245),(.25,1.26,1.18,.21),(1.37,1.11,1.31,.19),(1.93,.82,1.36,.16)],0,1)
# Staggered heavy hex plates replace the reference's scattered pieces with attached islands.
for row,(y,z,cols) in enumerate([(-2.39,.948,1),(-1.93,1.082,1),(-1.50,1.173,2),(-1.04,1.285,3),(-.56,1.357,2),(-.08,1.458,3),(.40,1.51,4),(.89,1.56,3),(1.37,1.61,4),(1.84,1.64,3)]):
 for j in range(cols):
  x=(j-(cols-1)/2)*.491
  zz=z-.15*abs(x)
  tile(A if row<2 else B,x,y,zz,.296 if row>1 else .254,.285,.095 if row<6 else .125,[2,1,2,2,1,7,1][(j+2*row)%7],math.pi/6,slope=.18)
  if (j+row)%3==1:tile(A if row<2 else B,x+.055,y-.12,zz+.098,.044,.042,.025,4,math.pi/6,n=4)
  if (j+2*row)%3==0 and row>1:beam(B,(x+.10,y-.18,zz+.007),(x+.196,y-.103,zz+.020),.018,.018,4)
  if (j+row)%4==2 and row>2:tile(B,x-.139,y+.095,zz-.047,.169,.166,.072,5,math.pi/6,n=6)
for s in [-1,1]:
 for i,y in enumerate([-1.46,-.70,.03,.78,1.49]):
  z=.77+y*.205
  prism(B,[(s*(.85+.09*i),y-.34,z),(s*1.36,y-.06,z+.21),(s*1.31,y+.28,z+.36),(s*.90,y+.26,z+.23)],(0,0,-.17),1 if i%2 else 2,0)
# Dense rear assembly, stepped back and above the main carapace. Continuous anchored back rack.
A='Aft_Drive_Bridge'
loft_y(A,[(1.67,.65,1.13,.47),(2.20,1.04,1.34,.49),(2.79,1.05,1.38,.59),(3.12,.84,1.4,.36)],0,1)
for x,y,z,w,d,h,mi in [(-.69,2.28,1.68,.53,.68,.69,1),(.15,2.39,1.80,.54,.67,.92,1),(.75,2.6,1.67,.59,.75,.69,2),(-.27,2.94,1.72,.45,.36,.46,7),(-.68,2.46,2.09,.37,.47,.32,2),(.76,2.77,2.04,.38,.48,.40,1),(.14,2.48,2.32,.37,.43,.28,2),(-.34,2.73,1.14,.62,.62,.61,0)]:
 box(A,x,y,z,w,d,h,mi)
 box(A,x,y+d*.51,z+.044,w*.40,.038,.072,4 if x in (-.69,.75,.14) else 5)
# Raised nodes are nested on solid shoulders at different depths, not suspended in air.
for x,y,z,w,d,h,m in [(-.95,2.10,1.84,.43,.40,.35,1),(-.88,2.24,2.04,.29,.32,.32,0),(.88,2.69,2.27,.28,.27,.25,1),(.37,2.71,2.05,.28,.33,.43,1),(-.20,2.47,1.98,.28,.32,.31,2)]:
 box(A,x,y,z,w,d,h,m)
 box(A,x,y-d*.52,z+.044,w*.40,.045,.050,4 if x<-.70 or x>.55 else 5)
ring(A,(0,1,0),(0,3.13,1.11),.39,.284,-.04,.13,7,n=8)
ring(A,(0,1,0),(0,3.13,1.11),.29,.237,.125,.161,4,n=8)
solid(A,(0,1,0),(0,3.13,1.11),.23,.095,.103,6,n=8)
for s,t in [(-1,'Port'),(1,'Starboard')]:
 A=t+'_Armour_Rail'
 # Angular shoulder cheek. Oversized interface and uneven hex armour make the shell visibly unlike a skin swap.
 loft_y(A,[(-1.03,.26,.66,.25),(-.44,.58,.72,.49),(.4,.73,.81,.60),(1.1,.71,.88,.57),(1.64,.46,.86,.39),(1.97,.31,.80,.28)],0,7)
 # Loft shoulder coordinates are centered per side.
 v,f,ids=G[A];G[A][0]=[V((p.x+s*1.81,p.y,p.z)) for p in v]
 for j,(x,y,z,rad) in enumerate([(1.61,-.70,1.09,.32),(1.78,-.14,1.26,.40),(2.08,.47,1.36,.39),(1.72,.63,1.40,.36),(2.08,1.08,1.39,.38),(1.71,1.37,1.25,.39)]):
  tile(A,s*x,y,z,rad,rad,.11,[1,2,7][j%3],math.pi/6,slope=.12)
 c=(s*2.40,.63,.806)
 ring(A,(s,0,0),c,.576,.461,-.02,.156,2,n=10,phase=math.pi/10)
 ring(A,(s,0,0),c,.475,.414,.14,.233,0,n=10,phase=math.pi/10)
 ring(A,(s,0,0),c,.418,.359,.214,.244,4,n=10,phase=math.pi/10)
 ring(A,(s,0,0),c,.36,.31,.11,.228,5,n=10,phase=math.pi/10)
 solid(A,(s,0,0),c,.309,.113,.159,6,n=10)
 solid(A,(s,0,0),c,.134,.162,.177,5,n=6)
 for k in [0,2,4,6,8]: ring(A,(s,0,0),c,.548,.513,.157,.172,4,n=10,arc=[k],phase=math.pi/10)
 for j in range(4):
  box(A,s*(2.268+.041*(j%3)),-.49+.077*j,.56+.065*j,.047,.097,.034,4 if j in [1,3] else 5)
 # Stage the large hard-edged nacelle leg and the multiple sizes of fixtures relative to their articulated mounts.
 A=t+'_Ventral_Fin'
 prism(A,[(s*2.01,1.18,.410),(s*2.70,1.37,-.12),(s*2.99,2.68,-1.13),(s*2.71,2.79,-1.19),(s*2.34,2.35,-.73),(s*2.02,1.77,-.58)],(s*.123,.021,.005),1,0)
 beam(A,(s*2.61,1.55,-.298),(s*2.88,2.51,-1.00),.055,.038,7)
 beam(A,(s*2.83,2.36,-.91),(s*2.90,2.54,-1.028),.021,.018,4)
 A=t+'_Dorsal_Fin'
 prism(A,[(s*1.32,.9,.99),(s*1.43,1.31,1.65),(s*1.57,2.05,2.36),(s*1.74,2.20,2.39),(s*1.86,2.32,1.78),(s*1.86,2.58,1.27),(s*1.59,2.25,1.07)],(s*.14,.02,.012),1,2)
 beam(A,(s*1.74,2.23,2.25),(s*1.88,2.29,1.84),.028,.023,4)
 A=t+'_Lift_Pod'
 c=(s*1.82,.55,-.48)
 solid(A,(0,0,-1),c,.478,-.14,.34,0,n=8);ring(A,(0,0,-1),c,.446,.295,.29,.40,7,n=8,phase=0)
 ring(A,(0,0,-1),c,.297,.235,.399,.421,4,n=8);solid(A,(0,0,-1),c,.234,.362,.375,6,n=8)
 for x in [-.31,.31]:
  box(A,s*1.82+x,.55,-.718,.20,.47,.14,1)
  box(A,s*1.82+x,.30,-.758,.085,.035,.029,4)
 A=t+'_Aft_Thruster'
 c=(s*1.76,2.75,.575)
 solid(A,(0,1,0),c,.39,-.24,.31,1,n=8);ring(A,(0,1,0),c,.393,.263,.285,.411,7,n=8)
 ring(A,(0,1,0),c,.266,.212,.409,.43,4,n=8);solid(A,(0,1,0),c,.211,.39,.395,6,n=8)
 A=t+'_Utility_Socket'
 for j in range(3):
  x=s*(1.46+.24*j);y=-.94+.085*j;z=.04-.173*j
  box(A,x,y,z,.44,.43,.41,0 if j!=1 else 1)
  box(A,x,y-.23,z,.18,.045,.07,4 if j==1 else 5)
# Mesh aggregation per mount. Asset wrappers are the shared anchors rather than duplicate armature.
nodes={}
for a,(verts,faces,mi) in G.items():
 assert a in P
 pos=V(P[a]['world_blender_xyz'])
 j=bpy.data.objects.new('Kit__'+a,None);j.parent=root;j.location=pos;j.empty_display_size=.095;coll.objects.link(j);j['chassis_anchor']=a
 mesh=bpy.data.meshes.new('SX__'+a);mesh.from_pydata([v-pos for v in verts],[],faces);mesh.validate();mesh.update()
 for m in mats:mesh.materials.append(m)
 for p,mi in zip(mesh.polygons,mi):p.material_index=mi
 m=bmesh.new();m.from_mesh(mesh);bmesh.ops.recalc_face_normals(m,faces=list(m.faces));m.to_mesh(mesh);m.free()
 for p in mesh.polygons:p.use_smooth=False
 o=bpy.data.objects.new('Shell__'+a,mesh);o.parent=j;coll.objects.link(o)
 mesh.calc_loop_triangles()
 nodes[a]={'wrapper':j.name,'mesh':o.name,'world_blender_xyz':list(pos),'gltf_xyz':[pos.x,pos.z,-pos.y],'triangles':len(mesh.loop_triangles),'materials_used':len({p.material_index for p in mesh.polygons})}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest={'id':'sx-sigma-dronebinder-shell','chassis_blend_sha256':sha(BASE/'ASTROMECHA-Shared-Chassis.blend'),'chassis_glb_sha256':sha(BASE/'ASTROMECHA-Shared-Chassis.glb'),'axes':{'blender_nose':'-Y','gltf_nose':'+Z'},'rig_test':'At rest reparent each wrapper to its anchor with no retained offset (wrapper local identity).','mesh_sections':len(nodes),'mesh_triangles':sum(v['triangles'] for v in nodes.values()),'mounts':nodes}
(OUT/'mounts.json').write_text(json.dumps(manifest,indent=2)+'\n')
for o in coll.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(OUT/'SX-Sigma-Dronebinder-Shell.glb'),use_selection=True,export_yup=True,export_materials='EXPORT',export_animations=False,export_extras=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'SX-Sigma-Dronebinder-Shell.blend'),compress=True)
# Parent frame is appended into this disposable render scene only; do not bake it into either edit asset.
with bpy.data.libraries.load(str(BASE/'ASTROMECHA-Shared-Chassis.blend'),link=False) as (data,loaded):
 loaded.collections=[n for n in data.collections if n.startswith('COMMON FOOTPRINT')]
for c in loaded.collections:scene.collection.children.link(c)
def aim(o,target):o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
def stage(n,k,p,t):
 o=bpy.data.objects.new(n,k);o.location=p;aim(o,t);scene.collection.objects.link(o);return o
for n,p,e,w,color in [('large neutral',(2,-7,9),1800,7,(.92,.96,1)),('front soft',(-4,-6,4),550,5,(.74,.82,1)),('rear lime rim',(3,6,6.5),1750,5,(.82,1,.53)),('side reflector',(6,1,3),600,4,(.99,.95,.85))]:
 l=bpy.data.lights.new(n,'AREA');l.energy=e;l.size=w;l.color=color;stage(n,l,p,(0,0,.4))
scene.world=bpy.data.worlds.new('Neutral review');scene.world.use_nodes=True;scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.30
scene.render.engine='CYCLES';scene.cycles.samples=42;scene.cycles.use_denoising=False;scene.render.film_transparent=True
scene.render.image_settings.color_mode='RGBA'
for n,p,t,zoom,wh in [('hero',(9.8,-11.0,4.65),(0,-.49,.55),10.65,(1200,760)),('side',(15,0,.52),(0,-.47,.54),9.1,(690,480)),('top',(0,-.47,17),(0,-.47,0),9.6,(690,570)),('front',(0,-17,1.0),(0,0,.65),7.4,(630,435))]:
 c=bpy.data.cameras.new(n);o=stage(n,c,p,t);c.type='ORTHO';c.ortho_scale=zoom
 scene.camera=o;scene.render.resolution_x,scene.render.resolution_y=wh;scene.render.resolution_percentage=100
 scene.render.filepath=str(OUT/(n+'.png'));bpy.ops.render.render(write_still=True)
