"""NX-7 visual shell; run Blender -b -t 8 --python build.py [-- /path/to/shared-chassis]."""
import bpy, math, mathutils, hashlib, json, os, sys
from pathlib import Path
from collections import defaultdict
D=Path(__file__).resolve().parent
CH=(Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else D.parent/'shared-astro-chassis').resolve()
A=json.loads((CH/'hardpoints.json').read_text())
V=mathutils.Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
C=bpy.data.collections.new("NX-7 | removable visual kit");S.collection.children.link(C)
root=bpy.data.objects.new('NX7_Viper_Shell',None);C.objects.link(root)
P=defaultdict(lambda:[[],[],[]])
def material(name,rgb,metal,rough,emission=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
 if emission:
  bs.inputs['Emission Color'].default_value=(*rgb,1);bs.inputs['Emission Strength'].default_value=emission
 return m
M=[
 material('01 | plum hardcoat',(.048,.025,.084),.58,.33),
 material('02 | lavender strike facets',(.119,.075,.172),.44,.36),
 material('03 | graphite shell substrate',(.026,.020,.038),.61,.38),
 material('04 | pink-prism canopy',(.174,.015,.160),.42,.17),
 material('05 | iris glass facets',(.075,.004,.091),.47,.19),
 material('06 | ion magenta',(.83,.038,.41),.30,.31,2.5),
 material('07 | silvered pink stencil',(.58,.246,.442),.48,.36,.30),
 material('08 | black cowl interior',(.012,.009,.017),.28,.48)
]
pl,lav,sub,glass,iris,light,logo,black=range(8)

def emit(a, verts, faces, mats):
 assert a in A
 v,f,m=P[a];d=len(v);v.extend(V(p) for p in verts);f.extend(tuple(i+d for i in face) for face in faces);m.extend(mats)
def skin(a,w,mat,reverse=False):
 if reverse:w=list(reversed(w))
 emit(a,w,[tuple(range(len(w)))],[mat])
def panel(a,upper,lower,top=pl,side=sub,stroke=None):
 # Two matching topology rings, predominantly authored as planar quads.
 assert len(upper)==len(lower)
 n=len(upper)
 emit(a,lower+upper,[tuple(reversed(range(n))),tuple(i+n for i in range(n)),*[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]],[side,top]+[stroke if stroke is not None and i%2==0 else side for i in range(n)])
def loft(a,seq,styles):
 # Hand-authored transverse rings: nose to stern. Each ring follows the same winding.
 n=len(seq[0]);f=[tuple(reversed(range(n)))];m=[styles[-1]]
 for j in range(len(seq)-1):
  for i in range(n):
   # Fixed triangle diagonal keeps compound profile transitions deliberately faceted.
   x=j*n+i;y=j*n+(i+1)%n
   f.extend([(x,y,y+n),(x,y+n,x+n)])
   shade=styles[i%len(styles)]
   if shade==glass and ((j+i)%3==0):fshade=iris
   else:fshade=shade
   m.extend([shade,fshade])
 f.append(tuple(range((len(seq)-1)*n,len(seq)*n)));m.append(styles[-1]);emit(a,[v for r in seq for v in r],f,m)
def cutbeam(a,p,q,w,h,c,ma):
 p,q=V(p),V(q);d=(q-p).normalized();k=V((0,0,1)) if abs(d.z)<.96 else V((0,1,0))
 x=(d.cross(k)).normalized();y=d.cross(x)
 ring=[(-w+c,-h),(w-c,-h),(w,-h+c),(w,h-c),(w-c,h),(-w+c,h),(-w,h-c),(-w,-h+c)]
 loft(a,[[tuple(o+u*x+v*y) for u,v in ring] for o in (p,q)],[ma])
def ribbon(a,p,q,width,mat,normal=(0,0,1)):
 p,q=V(p),V(q);w=(q-p).normalized().cross(V(normal)).normalized()*width*.5
 skin(a,[p+w,p-w,q-w,q+w],mat)
def facetpoly(y,w,zmini,zedge,zpeak):
 # Dart bulkhead, continuous pointed center ridge and straight cants.
 return [(-w*.45,y,zmini),(-w,y,zedge-.12),(-w,y,zedge),(-w*.53,y,zpeak-.075),(0,y,zpeak),(w*.53,y,zpeak-.075),(w,y,zedge),(w,y,zedge-.12),(w*.45,y,zmini)]

prow='Prow_Cassette'; crown='Dorsal_Shell'; a='Sensor_Insert'
# Long nose skirt, narrowing to a bifaceted beak. Opaque cockpit insert fits between the lavender strikes.
nose=[(-3.91,.067,.22,.353,.389),(-3.48,.24,.205,.403,.492),(-2.78,.40,.253,.529,.655),(-2.05,.55,.275,.687,.853),(-1.35,.66,.37,.855,1.02),(-.92,.68,.48,.905,1.02),(-.62,.61,.58,.855,.94)]
loft(prow,[facetpoly(*r) for r in nose],[sub,pl,lav,pl,pl,lav,pl,sub,sub])
win=[(-3.79,.039,.364,.393,.419),(-3.41,.172,.41,.474,.548),(-2.79,.29,.52,.602,.753),(-2.04,.386,.66,.763,.982),(-1.43,.458,.80,.893,1.196),(-.99,.406,.83,.944,1.218),(-.72,.323,.84,.941,1.096)]
loft(prow,[facetpoly(*r) for r in win],[sub,iris,glass,glass,glass,glass,iris,sub,sub])
for side in [-1,1]:
 s=side
 for i in [0,1,2,3,4,5]:
  y,w,mi,ze,zp=win[i];Y,W,MI,ZE,ZP=win[i+1]
  ribbon(prow,(s*w*1.01,y,ze+.01),(s*W*1.01,Y,ZE+.01),.018,light)
 # Deliberately interrupted shoulder glass strike; no laser, exterior material detail only.
 for i,j in [(1,2),(3,4),(4,5)]:
  y,w,mi,ze,zp=win[i];Y,W,MI,ZE,ZP=win[j]
  ribbon(prow,(s*w*.51,y,zp-.067),(s*W*.51,Y,ZP-.067),.014,logo)
 # Twin underhung forward hanger talons remain clear of the outer lift units.
 A1=[(s*.35,-3.20,-.058),(s*.64,-2.72,-.023),(s*.88,-2.26,.31),(s*.64,-1.19,.44),(s*.43,-1.46,.20)]
 B1=[(x+s*.07,y+.02,z-.196) for x,y,z in A1]
 panel(prow,A1,B1,pl,sub,lav)
 ribbon(prow,(s*.681,-2.69,-.080),(s*.899,-2.29,.239),.028,light,(s,0,.22))
cutbeam(a,(0,-3.93,.283),(0,-3.65,.315),.096,.053,.026,sub)
cutbeam(a,(0,-3.946,.287),(0,-3.924,.291),.067,.028,.016,logo)
# Low dorsal spine behind canopy. Broad winged shoulder roots appear attached, but do not cover articulation gaps.
loft(crown,[facetpoly(y,w,minz,e,p) for y,w,minz,e,p in [
 (-.85,.57,.71,.924,1.104),(-.19,.73,.65,.966,1.249),(.46,.84,.606,1.025,1.222),(1.13,.75,.66,.997,1.154),(1.87,.575,.675,.949,1.101),(2.56,.51,.73,.958,1.090)
]],[sub,pl,lav,pl,pl,lav,pl,sub,sub])
for s in [-1,1]:
 # Dorsal cheek petals create setback, tip and kink. These are independent steel blocks, not floating badges.
 Q=[(s*.56,-.32,.975),(s*.69,.15,1.183),(s*1.41,.47,1.069),(s*1.59,.91,1.046),(s*1.25,1.29,1.145),(s*.74,1.14,1.239)]
 panel(crown,Q,[(x,y,z-.17) for x,y,z in Q],pl,sub,lav)
 ribbon(crown,Q[2],Q[3],.025,logo)
 aft='Aft_Drive_Bridge'
 cutbeam(aft,(s*.30,1.89,.64),(s*.42,2.85,.64),.10,.14,.055,sub)
 cutbeam(aft,(s*.42,2.835,.63),(s*.42,2.902,.63),.092,.082,.036,black)
 cutbeam(aft,(s*.42,2.902,.63),(s*.42,2.922,.63),.053,.032,.017,light)
def coin_profile(x,y,z,w,h):
 return [(x+u*w,y+v*h,z) for u,v in ((-.48,-1),(.48,-1),(1,-.48),(1,.48),(.48,1),(-.48,1),(-1,.48),(-1,-.48))]
def bell(a,x,y):
 # Louvered octagonal visual lift pod: visible polygonal lip and recessed luminous inner corners.
 stages=[(-.32,.334,.392),(-.445,.447,.484),(-.74,.449,.455),(-.87,.391,.377),(-.914,.342,.335),(-.920,.255,.249),(-.851,.196,.19),(-.759,.157,.15)]
 r=[coin_profile(x,y,z,w,l) for z,w,l in stages]
 n=8; verts=sum(r,[]);faces=[tuple(reversed(range(n)))];mats=[sub]
 for j in range(len(r)-1):
  for i in range(n):
   k=(i+1)%n;faces.append(tuple([j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i][::-1]));mats.append([sub,pl,lav,sub,light,iris,black][j])
 faces.append(tuple((len(r)-1)*n+i for i in range(n)));mats.append(black)
 emit(a,verts,faces,mats)
 for side in (-1,1):
  cutbeam(a,(x+side*.435,y-.25,-.67),(x+side*.435,y+.22,-.67),.019,.034,.008,light)
def badge(a,s):
 # Angular diamond split in four wedges; projected onto the flat exterior mounting inset.
 cx=s*2.604;cy=.577;cz=.954
 def p(u,v):return (cx+s*(.123*v+.028*u),cy+u,cz+v)
 outer=[(0,.22),(.163,0),(0,-.22),(-.163,0)]
 inner=[(0,.125),(.093,0),(0,-.125),(-.093,0)]
 for i in range(4):
  j=(i+1)%4;skin(a,[p(*outer[i]),p(*outer[j]),p(*inner[j]),p(*inner[i])],logo,reverse=(s<0))
 skin(a,[p(0,.060),p(.035,0),p(0,-.060),p(-.035,0)],logo,reverse=(s<0))
for s,name in [(-1,'Port'),(1,'Starboard')]:
 o=name+'_Armour_Rail'
 # Lateral shell hard-plane with a swept-away front notch and swept rear upstand.
 # Planar outboard badge panel; deliberate width maintained by underside rather than added floating detail.
 out=[(s*2.38,-.58,.54),(s*2.52,-.65,.87),(s*2.64,1.21,1.34),(s*2.53,1.49,1.18),(s*2.48,1.43,.50),(s*2.42,.35,.35)]
 inn=[(s*1.26,-.64,.49),(s*1.41,-.59,.89),(s*1.922,1.22,1.45),(s*1.83,1.58,1.24),(s*1.76,1.51,.47),(s*1.70,.36,.33)]
 n=len(out);f=[(0,1,2),(0,2,5),(2,3,4),(2,4,5),(n,n+2,n+1),(n,n+5,n+2),(n+2,n+4,n+3),(n+2,n+5,n+4)]
 f.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
 emit(o,out+inn,f if s>0 else [tuple(reversed(z)) for z in f],[pl,pl,lav,pl,sub,pl,pl,sub,lav,lav,sub,lav,sub,pl])
 cutbeam(o,(s*2.649,.983,1.281),(s*2.640,1.177,1.334),.033,.027,.013,light)
 cutbeam(o,(s*2.608,1.348,.884),(s*2.592,1.420,.579),.029,.025,.012,light)
 badge(o,s)
 def plate_uv(u,v):
  a1,b1,c1,d1=map(V,(out[1],out[2],inn[2],inn[1]))
  if u>=v:q=a1+(b1-a1)*u+(c1-b1)*v
  else:q=a1+(c1-d1)*u+(d1-a1)*v
  return q+V((0,0,.010))
 # Broken, low-contrast diagonal vents on the broad purple shoulder plane.
 for u in (.19,.31,.43):
  skin(o,[plate_uv(u,.53),plate_uv(u+.026,.53),plate_uv(u+.137,.82),plate_uv(u+.106,.82)],sub,reverse=(s<0))

 # Aft shoulder cartridge sits behind negative space; no bridging to the opposite side.
 aft=name+'_Aft_Thruster'
 cutbeam(aft,(s*1.79,1.94,.59),(s*1.85,2.96,.58),.283,.232,.073,sub)
 cutbeam(aft,(s*1.85,2.76,.58),(s*1.876,3.071,.559),.246,.195,.068,pl)
 cutbeam(aft,(s*1.877,3.066,.56),(s*1.877,3.113,.56),.181,.127,.052,black)
 for q in (-1,1):
  cutbeam(aft,(s*1.875+q*.09,3.107,.563),(s*1.877+q*.09,3.141,.56),.055,.071,.025,light)
 # Offset dorsal fins, steep back with broad high tip, independently removable.
 fin=name+'_Dorsal_Fin'
 R=[(s*1.14,.69,.844),(s*1.33,1.13,1.118),(s*1.50,2.70,1.648),(s*1.54,2.91,1.573),(s*1.43,2.69,1.095),(s*1.39,1.23,.956)]
 panel(fin,R,[(x+s*.165,y+.018,z-.065) for x,y,z in R],pl,sub,lav)
 ribbon(fin,(s*1.510,2.63,1.605),(s*1.534,2.846,1.596),.027,light,(s,0,.5))
 # Near-vertical lower dagger, surface folds are planar and run through the fixed leading spar.
 fin=name+'_Ventral_Fin'
 R=[(s*2.49,1.07,.419),(s*2.47,1.56,.396),(s*2.62,2.45,-1.16),(s*2.51,2.37,-1.28),(s*2.17,1.71,-.45),(s*2.14,1.30,-.03)]
 panel(fin,R,[(x-s*.21,y-.11,z+.073) for x,y,z in R],pl,sub,lav)
 ribbon(fin,(s*2.503,1.551,.316),(s*2.631,2.396,-1.081),.033,light,(s,0,.12))
 # Utility collar and downward-looking octagonal module.
 o=name+'_Utility_Socket'
 cutbeam(o,(s*1.62,-.12,.192),(s*1.65,-1.045,.103),.22,.19,.077,sub)
 cutbeam(o,(s*1.66,-.92,.111),(s*1.68,-1.311,.04),.20,.153,.043,pl)
 cutbeam(o,(s*1.68,-1.302,.046),(s*1.68,-1.350,.044),.123,.100,.038,black)
 cutbeam(o,(s*1.68,-1.346,.057),(s*1.68,-1.372,.051),.077,.016,.009,logo)
 o=name+'_Lift_Pod';bell(o,s*1.82,.532)

wrappers={}
triangles=0
for a,(verts,faces,mats) in P.items():
 origin=V(A[a]['world_blender_xyz'])
 w=bpy.data.objects.new('Kit__'+a,None);C.objects.link(w);w.parent=root;w.location=origin;w.empty_display_type='PLAIN_AXES';w.empty_display_size=.14
 w['chassis_anchor']=a
 mm=bpy.data.meshes.new(a+' | painted shell');mm.from_pydata([v-origin for v in verts],[],faces);mm.update()
 # Recalculate face normals across every closed component and triangulate explicit nonplanar transitions.
 import bmesh
 bm=bmesh.new();bm.from_mesh(mm)
 for m in M:mm.materials.append(m)
 assert len(mm.polygons)==len(mats)
 for f,i in zip(bm.faces,mats):f.material_index=i;f.smooth=False
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
 bmesh.ops.triangulate(bm,faces=bm.faces,quad_method='FIXED',ngon_method='BEAUTY')
 bm.to_mesh(mm);bm.free();mm.update()
 assert not mm.validate()
 o=bpy.data.objects.new('ShellMesh__'+a,mm);C.objects.link(o);o.parent=w
 o['detachable']=True
 mm.calc_loop_triangles();triangles+=len(mm.loop_triangles)
 wrappers[a]={'wrapper':w.name,'mesh':o.name,'world_blender_xyz':list(origin),'glTF_translation':[origin.x,origin.z,-origin.y]}
assert not any(p.use_smooth for o in C.objects if o.type=='MESH' for p in o.data.polygons)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
manifest={'kit':'NX-7 Viper','root':root.name,'chassis_glb_sha256':sha(CH/'ASTROMECHA-Shared-Chassis.glb'),'chassis_blend_sha256':sha(CH/'ASTROMECHA-Shared-Chassis.blend'),'wrappers':wrappers,'triangles':triangles,'mounting':'Set chassis and shell to matching local origin. Reparent each shell wrapper under exact named chassis anchor and set the wrapper local transform to identity. GLB is shell-only.'}
(D/'mount-map.json').write_text(json.dumps(manifest,indent=2)+'\n')
for o in C.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
# Keep author material swatches in the edit file. Pack the game's three 16x1
# texture maps into one shared material so each detach group has only one draw surface.
bpy.ops.wm.save_as_mainfile(filepath=str(D/'NX7-Viper-Shell.blend'),compress=True)
import zlib, struct
def srgb(x):
 return 12.92*x if x <= .0031308 else 1.055*x**(1/2.4)-.055
def png(n,values,data=False):
 row=bytes(round(min(max(x,0),1)*255) for rgb in values for x in rgb)
 def ch(t,v):return struct.pack('>I',len(v))+t+v+struct.pack('>I',zlib.crc32(t+v))
 p=D/(n+'.png');p.write_bytes(bytes.fromhex('89504e470d0a1a0a')+ch(b'IHDR',struct.pack('>IIBBBBB',16,1,8,2,0,0,0))+ch(b'IDAT',zlib.compress(bytes(1)+row+row[-3:]*(16-len(values))))+ch(b'IEND',b''))
 im=bpy.data.images.load(str(p));im.colorspace_settings.name='Non-Color' if data else 'sRGB';im.pack();return im
pn=[m.node_tree.nodes.get('Principled BSDF').inputs for m in M]
col=png('palette-base',[[srgb(x) for x in q['Base Color'].default_value[:3]] for q in pn])
mr=png('palette-roughmetal',[(1,q['Roughness'].default_value,q['Metallic'].default_value) for q in pn],True)
em=png('palette-emission',[[srgb(x*q['Emission Strength'].default_value/2.5) for x in q['Emission Color'].default_value[:3]] for q in pn])
kitmat=material('Viper | PBR palette',(.5,.5,.5),.4,.36)
nt=kitmat.node_tree;n=nt.nodes;p=n.get('Principled BSDF')
def samp(im):
 t=n.new('ShaderNodeTexImage');t.image=im;t.interpolation='Closest';t.extension='EXTEND';return t.outputs['Color']
connect=nt.links.new
connect(samp(col),p.inputs['Base Color'])
sep=n.new('ShaderNodeSeparateColor');connect(samp(mr),sep.inputs[0]);connect(sep.outputs['Green'],p.inputs['Roughness']);connect(sep.outputs['Blue'],p.inputs['Metallic'])
connect(samp(em),p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=2.5
for o in C.objects:
 if o.type!='MESH':continue
 uv=o.data.uv_layers.new(name='Palette')
 for f in o.data.polygons:
  for i in f.loop_indices:uv.data[i].uv=((f.material_index+.5)/16,.5)
 o.data.materials.clear();o.data.materials.append(kitmat)
bpy.ops.export_scene.gltf(filepath=str(D/'NX7-Viper-Shell.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_extras=True)

# Open exact, independent GLB below the shell solely for review renders; don't save either file again.
bpy.ops.import_scene.gltf(filepath=str(CH/'ASTROMECHA-Shared-Chassis.glb'))
S.frame_set(1)
for o in S.objects:
 if o.animation_data:o.animation_data_clear()
# Orthographic view matching concept read: pointed nose left, appreciable wing and paired ventral pods.
def aim(o,p,t):
 o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
def add(n,d,p,t):
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);aim(o,p,t);return o
w=bpy.data.worlds.new('Hangar backdrop');w.use_nodes=True;w.node_tree.nodes.get('Background').inputs[0].default_value=(.125,.135,.17,1);w.node_tree.nodes.get('Background').inputs[1].default_value=.44;S.world=w
for n,p,e,w,col in [('Key',(1,-4,7),1180,5.2,(1,.914,.94)),('Port rim',(-4,3,5),1490,3.7,(.70,.78,1)),('Violet fill',(6,2,3),970,5,(.89,.70,1)),('Belly bounce',(2,-3,-3),340,4.4,(1,.67,.89))]:
 d=bpy.data.lights.new(n,'AREA');d.energy=e;d.size=w;d.color=col;add(n,d,p,(0,0,.1))
S.render.engine='CYCLES';S.cycles.samples=36;S.cycles.use_denoising=False;S.render.resolution_x=1200;S.render.resolution_y=760;S.render.film_transparent=True
cam=bpy.data.cameras.new('Orthos');cam.type='ORTHO';o=add('Preview cam',cam,(8,-11,5),(0,0,.23));S.camera=o
S.use_nodes=True;nt=S.node_tree;nt.nodes.clear();rl=nt.nodes.new('CompositorNodeRLayers');g=nt.nodes.new('CompositorNodeGlare');g.glare_type='FOG_GLOW';g.threshold=1.22;g.size=7;g.quality='MEDIUM';out=nt.nodes.new('CompositorNodeComposite');nt.links.new(rl.outputs['Image'],g.inputs['Image']);nt.links.new(g.outputs['Image'],out.inputs['Image'])
for n,loc,t,scale,pct in [('hero',(8.5,-10.0,4.2),(0,-.28,.28),9.02,100),('front',(0,-13,.64),(0,0,.61),6.1,53),('side',(13,0,.84),(0,-.36,.47),8.0,53),('top',(0,0,15),(0,0,0),8.5,55)]:
 aim(o,loc,t)
 if n=='top':o.rotation_euler.rotate_axis('Z',math.pi/2)
 cam.ortho_scale=scale;S.render.resolution_percentage=pct;S.render.filepath=str(D/('viper-'+n+'.png'));bpy.ops.render.render(write_still=True)
