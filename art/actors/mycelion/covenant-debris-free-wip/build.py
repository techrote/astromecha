from pathlib import Path
import bpy, math, json
from mathutils import Vector
from collections import defaultdict
D=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
A=bpy.data.collections.new("MC-9 COVENANT | actor"); S.collection.children.link(A)
V=Vector
def mat(n,c,m=.45,r=.43,e=0):
 a=bpy.data.materials.new(n); a.diffuse_color=(*c,1);a.use_nodes=True
 p=a.node_tree.nodes.get("Principled BSDF")
 for k,val in [('Base Color',(*c,1)),('Metallic',m),('Roughness',r),('Emission Color',(*c,1)),('Emission Strength',e)]:p.inputs[k].default_value=val
 return a
bone=mat('01 · ceramic armour | ivory',(.49,.47,.415),.24)
iv2=mat('02 · ceramic bevels | warm grey',(.24,.225,.199),.41)
teal=mat('03 · fleet teal',(.038,.232,.254),.43)
t2=mat('04 · dark teal cuts',(.017,.093,.115),.52)
dark=mat('05 · exposed graphite chassis',(.036,.045,.056),.64)
steel=mat('06 · worn steel struts',(.128,.14,.152),.68)
black=mat('07 · recess',(.012,.015,.02),.22)
amber=mat('08 · amber emitters',(1,.261,.019),.20,.35,2.25)
gold=mat('09 · oxidised clamp',(.35,.155,.048),.72)
white=mat('10 · hot aperture',(1,.642,.22),.1,.28,3.8)
MS=[bone,iv2,teal,t2,dark,steel,black,amber,gold,white]
CPU=defaultdict(lambda:[[],[],[]]); NE= {}
def joint(n,p,parent=None):
 o=bpy.data.objects.new(n,None);A.objects.link(o);o.empty_display_size=.18
 o.parent=parent;o.location=V(p)-(NE[parent.name] if parent else V((0,0,0)));NE[n]=V(p)
 return o
root=joint('Covenant_MC9',(0,0,0))
body=joint('Swarm_chassis',(0,.35,3.5),root)
head=joint('Sensor_pitch',(0,-1.08,3.78),body)
def part(n,P,F,M,g):
 a,b,c=CPU[g.name]; idx=len(a); a.extend(V(p)-NE[g.name] for p in P); b.extend(tuple(idx+i for i in f) for f in F); c.extend(MS.index(m) for m in M)
def cross(w,h,f):
 return [(-w+f,-h),(w-f,-h),(w,-h+f),(w,h-f),(w-f,h),(-w+f,h),(-w,h-f),(-w,-h+f)] if f else [(-w,-h),(w,-h),(w,h),(-w,h)]
def loft(n,a,b,sections,m,g=body,trim=None,roll=0):
 a,b=V(a),V(b); u=(b-a).normalized();k=V((0,0,1))
 if abs(u.dot(k))>.96:k=V((0,1,0))
 x=u.cross(k).normalized(); y=u.cross(x); x,y=x*math.cos(roll)+y*math.sin(roll), y*math.cos(roll)-x*math.sin(roll)
 P=[]
 for t,w,h,c,*off in sections:
  ox,oy=(off or [0,0]);P.extend(a+(b-a)*t+x*(px+ox)+y*(py+oy) for px,py in cross(w,h,c))
 k=len(P)//len(sections); F=[tuple(reversed(range(k)))]; M=[trim or m]
 for j in range(len(sections)-1):
  z=j*k
  for i in range(k):
   q=(i+1)%k; F.append((z+i,z+q,z+k+q,z+k+i));M.append((trim or m) if k==8 and i%2 else m)
 F.append(tuple(range(len(P)-k,len(P))));M.append(trim or m);part(n,P,F,M,g)
def beam(n,a,b,w,h,m=steel,g=body,f=0):
 loft(n,a,b,[(0,w,h,f),(1,w,h,f)],m,g)
def plate(n,a,b,w,h,m=bone,g=body,split=.23,r=0):
 t=m if m in (steel,dark,black,gold,amber,white) else (iv2 if m in (bone,iv2) else t2)
 c=min(w*.16,h*.46)
 loft(n,a,b,[(0,w*.41,h*.54,c*.46),(split,w,h,c),(.78,w*.81,h*.85,c*.86),(1,w*.25,h*.47,c*.45)],m,g,t,r)
def hexpart(n,a,b,r,m,g=body,scale=1,k=6):
 a,b=V(a),V(b);d=(b-a).normalized();x=d.cross(V((1,0,0)) if abs(d.x)<.94 else V((0,1,0))).normalized();y=d.cross(x)
 P=[p+r*(math.cos(i*math.tau/k)*x+math.sin(i*math.tau/k)*y*scale) for p in (a,b) for i in range(k)]
 F=[tuple(reversed(range(k))),tuple(range(k,2*k))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
 part(n,P,F,[m]*len(F),g)
def lens(n,a,d,r,g=body):
 a,d=V(a),V(d).normalized()
 for l,rn,m in [(0,1.10,dark),(.085,.91,gold),(.144,.71,amber),(.20,.48,black),(.226,.28,white)]:
  hexpart(n,a+d*l,a+d*(l+.060),r*rn,m,g,k=8)
def slot(a,b,w,g,m=amber):
 beam('recess',a,b,w*1.55,w*.96,black,g)
 for i in range(3):
  aa=V(a).lerp(V(b),i/3+.047);bb=V(a).lerp(V(b),(i+1)/3-.041)
  beam('lit strip',aa+V((0,0,.031)),bb+V((0,0,.031)),w,w*.58,m,g)
# Deep, tapering graphite spine with recessed, articulated modules.
loft('spine',(0,-1.91,3.38),(0,2.78,3.57),[(0,.72,.50,.26),(.19,1.11,.63,.30),(.48,1.41,.82,.35),(.79,1.20,.69,.29),(1,.83,.58,.27)],dark,body,steel)
plate('stern keel',(0,.32,2.70),(0,2.72,2.63),.78,.34,steel)
for side in [-1,1]:
 s=side
 plate('folded carapace', (s*.37,-1.88,4.14),(s*1.57,1.39,4.38),.47,.20,bone,body,r=s*.38)
 plate('teal aft tile',(s*.89,1.13,4.27),(s*1.41,2.57,4.30),.57,.16,teal,body,r=-s*.27)
 plate('jaw-side floating armour',(s*.74,-1.7,3.31),(s*1.34,-.30,3.00),.34,.10,bone,head,r=s*.78)
 plate('split crown',(s*.22,-2.19,3.68),(s*.64,-.99,4.53),.39,.17,bone,head,r=s*.29)
 plate('crown blade',(s*.42,-2.32,3.87),(s*.91,-.69,4.60),.24,.14,bone,head,r=-s*.23)
 lens('eyebrow',(s*.47,-1.98,3.79),(s*.33,-1,.15),.19,head)
 lens('low sensor',(s*.51,-1.91,3.29),(s*.45,-1,0),.11,head)
 for j in range(5):
  y=-1.05+j*.61
  beam('diagonal chassis rib',(s*1.22,y,3.03),(s*1.69,y+.31,3.75),.09,.13,steel,body,.035)
  slot((s*1.51,y+.08,3.42),(s*1.60,y+.23,3.66),.036,body)
# Three visible outer structural shelves interrupt the central silhouette.
for side in [-1,1]:
 s=side
 for j in range(3):
  yy=-.53+j*.65
  plate('exposed angular chassis shelf',(s*1.23,yy-.32,3.24),(s*1.77,yy+.45,3.63),.20,.105,steel,body,r=s*.34)
  beam('clamp lug',(s*1.47,yy-.10,3.37),(s*1.79,yy+.14,3.54),.105,.081,gold,body,.019)
  slot((s*1.69,yy-.01,3.58),(s*1.77,yy+.35,3.64),.043,body)
 plate('jagged side lower edge',(s*1.11,-.83,3.12),(s*1.83,.13,2.82),.29,.10,bone,body,r=s*.70)
# Pointed sensor chin with open cheek lines; no humanoid face shell.
plate('central sensor mask',(0,-2.36,3.18),(0,-1.64,4.25),.54,.25,dark,head)
plate('long ceramic visor',(0,-2.42,3.78),(0,-.98,4.77),.43,.12,bone,head)
lens('main faceted optical emitter',(0,-2.29,3.55),(0,-1,-.19),.32,head)
lens('chin rangefinder',(0,-2.16,3.15),(0,-1,-.36),.14,head)
plate('lower central spear',(0,-2.26,3.08),(0,-.84,2.94),.38,.18,bone)
# Unequal shoulders, growth limbs and underslung thrust spars.
tags={}
for s,tag in [(-1,'Port'),(1,'Starboard')]:
 add=.22 if s==1 else 0
 sh=joint(tag+'_shoulder',(s*1.62,.37,3.93+add),body)
 el=joint(tag+'_elbow',(s*2.72,-.38,3.28+add),sh)
 tip=joint(tag+'_tool_mount',(s*2.48,-1.50,2.89+add),el)
 tags[tag]=(sh,el,tip)
 plate('shoulder black saddle',(s*1.35,1.02,4.00),(s*2.71,-.10,4.03+add),.74,.42,dark,sh,r=s*.22)
 for i in range(3):
  beam('saddle strut',(s*(1.40+i*.20),.98,4.30+add),(s*(2.15+i*.19),-.48,4.21+add),.13,.14,steel,sh,.05)
 for a,b,w,m,rr in [((1.45,1.1,4.75),(2.67,-.78,4.48),.48,teal,-.68),((2.06,1.28,4.74),(3.13,-.63,4.17),.47,bone if s<0 else teal,-.54),((2.89,.87,4.21),(3.55,-.32,3.62),.32,bone,.14)]:
  plate('shoulder broken laminate',(s*a[0],a[1],a[2]+add),(s*b[0],b[1],b[2]+add),w,.18,m,sh,r=s*rr)
 lens('shoulder inspection',(s*2.79,.07,3.71+add),(s,0,-.12),.28,sh)
 beam('tension hinge',(s*1.63,.26,3.73+add),(s*2.86,-.51,3.35+add),.32,.26,dark,sh,.10)
 plate('elbow armour',(s*2.91,.05,3.73+add),(s*2.75,-1.41,2.88+add),.40,.24,bone,el,r=s*.55)
 plate('elbow reinforcement',(s*3.14,-.02,3.56+add),(s*3.04,-1.25,3.04+add),.20,.15,steel,el)
 lens('elbow hub',(s*3.06,-.50,3.39+add),(s,0,0),.23,el)
 slot((s*3.03,-.24,3.50+add),(s*2.98,-1.12,3.13+add),.065,el)
 # Detached thigh-shaped engine fairings, pointed down/aft without feet.
 nac=joint(tag+'_thrust_gimbal',(s*1.25,1.01,2.73),body)
 plate('lower floating nacelle',(s*1.35,-.81,2.83),(s*1.94,1.59,.69),.70,.42,dark,nac,r=s*.12)
 plate('teal hip shield',(s*1.47,-.79,2.88),(s*2.13,.52,2.44),.53,.22,teal,nac,r=s*.35)
 plate('outboard ivory keel',(s*2.02,-.61,2.75),(s*2.54,1.13,.38),.43,.25,bone,nac,r=-s*.42)
 plate('inner medial blade',(s*1.14,-.64,2.35),(s*1.38,1.27,.44),.38,.23,bone,nac,r=s*.33)
 plate('facing shard',(s*1.89,-1.02,2.67),(s*2.24,-.26,1.65),.27,.14,iv2,nac)
 beam('exposed outer link',(s*1.77,.92,2.12),(s*2.39,1.25,1.21),.18,.16,steel,nac,.055)
 lens('lower gimbal',(s*2.25,.16,1.93),(s,0,-.3),.22,nac)
 for j in range(3):
  xx=s*(1.54+j*.22)
  beam('thrust recess',(xx,.27,1.21),(xx,.62,1.06),.115,.075,black,nac,.031)
  beam('thrust facet',(xx,.29,1.145),(xx,.58,1.02),.072,.041,amber,nac,.016)
# Fore tool is a purely visual game module. Its major volume is asymmetric and well forward.
sh,el,g=tags['Port']
loft('foretool segmented shell',(-2.49,-1.43,2.77),(-2.95,-5.91,2.06),[(0,.32,.32,.10),(.22,.60,.54,.16),(.62,.64,.43,.14),(.89,.53,.41,.14),(1,.45,.35,.12)],dark,g,steel)
for k in [-1,1]:
 for j in range(3):
  a=(-2.44+k*.40-.12*j,-1.85-j*1.26,3.08-.19*j);b=(-2.58+k*.42-.12*j,-2.97-j*1.23,2.91-.17*j)
  plate('laminated tool cap',a,b,.20,.105,bone,g,r=k*.34)
  beam('lower shale flank',(a[0]+k*.074,a[1],a[2]-.55),(b[0]+k*.074,b[1],b[2]-.55),.15,.11,steel,g,.04)
  slot((a[0]+k*.17,a[1]-.20,a[2]-.30),(b[0]+k*.17,b[1]+.22,b[2]-.27),.055,g)
 for j in range(2):
  x=-2.93+k*.27
  p=(x,-5.86,1.94+j*.30)
  beam('square recess',p,(x-.012,-6.06,p[2]-.021),.20,.133,steel,g,.041)
  beam('square amber aperture',(x,-6.04,p[2]),(x-.012,-6.12,p[2]-.021),.108,.065,amber,g,.021)
beam('floating spine of tool',(-2.59,-2.1,3.24),(-2.83,-4.87,2.94),.12,.104,steel,g,.04)
# Short offhand is a claw, readable both folded and unfolded.
_,_,g=tags['Starboard']
plate('auxiliary wrist',(2.59,-.70,3.26),(2.60,-1.96,2.88),.42,.27,dark,g)
plate('wrist ivory knuckle',(2.68,-1.04,3.53),(2.63,-2.04,3.14),.34,.13,bone,g,r=-.29)
for sg in [-1,1]:
 p=(2.6+sg*.30,-1.83,2.98); q=(2.6+sg*.42,-2.25,2.68);r=(2.6+sg*.19,-2.52,2.54)
 f=joint('Starboard_claw_'+('Outer' if sg>0 else 'Inner'),p,g)
 plate('angular folded finger',p,q,.155,.14,steel,f)
 plate('angular tip',q,r,.12,.10,bone,f)
 slot(q,V(q).lerp(V(r),.83),.043,f)
# Raised back and sparse linked swarm frame, biased strongly to starboard.
tow=joint('Rear_growth_frame',(2.04,1.84,4.50),body)
s0=(1.80,1.46,4.35);s1=(2.20,1.97,5.39);s2=(3.02,2.18,5.80);s3=(3.86,2.42,5.33);s4=(4.34,2.57,4.61);s5=(4.46,2.61,3.75);s6=(4.05,2.42,3.12)
for j,(a,b) in enumerate(zip([s0,s1,s2,s3,s4,s5],[s1,s2,s3,s4,s5,s6])):
 beam('growth facet backbone',a,b,.157,.139,dark,tow,.044)
 d=V((.045,-.10,.045))
 plate('segmented growth shell',V(a).lerp(V(b),.1)+d,V(a).lerp(V(b),.9)+d,.23,.12,teal if j in [1,3] else bone if j in [0,4] else steel,tow)
 if j not in [0,5]:slot(V(a).lerp(V(b),.15)+V((.14,-.04,0)),V(a).lerp(V(b),.80)+V((.14,-.04,0)),.045,tow)
 lens('swarm junction',b,(0,-1,.08),.125 if j!=3 else .213,tow)
plate('sparse inner sail spear',(2.28,2.05,4.98),(3.58,2.43,3.73),.31,.18,t2,tow,r=.61)
beam('back triangle linkage',(2.17,1.97,4.77),(3.94,2.58,3.19),.12,.10,steel,tow,.034)
beam('stern attachment',(1.10,1.99,3.37),(2.31,2.20,4.65),.25,.22,dark,tow,.06)
# Shoulder-top auxiliary slabs and aerials, all straight, nothing round.
for a,b,w in [((-.95,1.22,4.87),(-1.44,-2.00,4.81),.19),((-.75,1.48,4.98),(-.74,-1.44,4.99),.17)]:
 plate('dorsal rail',a,b,w,.12,dark); slot(V(a).lerp(V(b),.64),V(a).lerp(V(b),.98),.042,body)
plate('upper ivory crown spur',(.38,.41,4.56),(.81,1.55,5.26),.31,.16,bone)
for x,y,z,h in [(-.34,1.42,4.71,1.18),(.61,1.18,4.46,.91),(-1.51,1.36,4.46,.54)]:
 beam('mast foot',(x,y,z),(x,y,z+.18),.105,.09,steel,body,.022)
 beam('straight aerial',(x,y,z+.12),(x+.05,y+.10,z+h),.031,.033,dark,body)
 hexpart('mast cap',(x+.05,y+.10,z+h-.031),(x+.05,y+.10,z+h+.046),.048,steel)
for s in [-1,1]:
 lens('stern lamps',(s*.67,2.70,3.47),(s*.08,1,.04),.24,body)
 plate('aft fractured tile',(s*.72,2.1,4.07),(s*1.35,2.71,3.77),.31,.12,bone)
lens('stern center',(0,2.85,3.55),(0,1,0),.34,body)
# Bake flat parametric forms into a mesh per articulated zone, not hundreds of draw-call objects.
tri=0; polys=0; prims=0
for g,(P,F,I) in CPU.items():
 if not F: continue
 m=bpy.data.meshes.new(g+' · geometry');m.from_pydata(P,[],F);m.update()
 assert not m.validate(),g
 o=bpy.data.objects.new(g+'__Geometry',m);A.objects.link(o);o.parent=bpy.data.objects[g]
 for a in MS:m.materials.append(a)
 for p,i in zip(m.polygons,I):p.material_index=i;assert not p.use_smooth
 m.calc_loop_triangles();tri+=len(m.loop_triangles);polys+=len(F);prims+=len(set(I))
for n,axis,angle in [('Starboard_shoulder',2,-15),('Starboard_elbow',0,-19),('Starboard_claw_Inner',2,24),('Starboard_claw_Outer',2,-26),('Port_thrust_gimbal',0,8),('Starboard_thrust_gimbal',0,8)]:
 o=bpy.data.objects[n]
 for f,k in [(1,0),(23,angle),(46,0)]:
  o.rotation_euler[axis]=math.radians(k);o.keyframe_insert('rotation_euler',index=axis,frame=f)
S.frame_start=1;S.frame_end=46;S.frame_set(1)
stats=dict(triangles=tri,faces=polys,rig_nodes=len(NE),mesh_zones=len(CPU),material_primitives=prims,curves=0,subdivisions=0,smooth_faces=0)
(D/'geometry.json').write_text(json.dumps(stats,indent=2)+'\n')
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
# One tiny shared PBR atlas. Each face samples a palette texel; no per-panel shader state.
# The source .blend retains individual editable material slots after export.
import struct, zlib
def srgb(x):
 return 12.92*x if x <= .0031308 else 1.055*x**(1/2.4)-.055
def png(n, values, data=False):
 row=bytes(round(min(max(x,0),1)*255) for rgb in values for x in rgb)
 def ch(t,v):
  return struct.pack('>I',len(v))+t+v+struct.pack('>I',zlib.crc32(t+v))
 p=D/(n+'.png')
 p.write_bytes(bytes.fromhex('89504e470d0a1a0a')+ch(b'IHDR',struct.pack('>IIBBBBB',16,1,8,2,0,0,0))+ch(b'IDAT',zlib.compress(bytes(1)+row+row[-3:]*(16-len(values))))+ch(b'IEND',b''))
 im=bpy.data.images.load(str(p));im.colorspace_settings.name='Non-Color' if data else 'sRGB';im.pack();return im
pars=[m.node_tree.nodes.get('Principled BSDF').inputs for m in MS]
col=png('covenant-palette',[[srgb(x) for x in q['Base Color'].default_value[:3]] for q in pars])
rm=png('covenant-metal-rough',[(1,q['Roughness'].default_value,q['Metallic'].default_value) for q in pars],True)
em=png('covenant-emission',[[srgb(x*q['Emission Strength'].default_value/3.8) for x in q['Emission Color'].default_value[:3]] for q in pars])
merged=mat('Covenant_Palette_PBR',(.5,.5,.5))
ns=merged.node_tree.nodes; link=merged.node_tree.links.new; shader=ns.get('Principled BSDF')
def sampler(im):
 t=ns.new('ShaderNodeTexImage');t.image=im;t.interpolation='Closest';t.extension='EXTEND';return t.outputs['Color']
link(sampler(col),shader.inputs['Base Color'])
sep=ns.new('ShaderNodeSeparateColor');link(sampler(rm),sep.inputs[0]);link(sep.outputs['Green'],shader.inputs['Roughness']);link(sep.outputs['Blue'],shader.inputs['Metallic'])
link(sampler(em),shader.inputs['Emission Color']);shader.inputs['Emission Strength'].default_value=3.8
saved=[]
for o in A.objects:
 if o.type!='MESH':continue
 idx=[p.material_index for p in o.data.polygons];saved.append((o,idx))
 uv=o.data.uv_layers.new(name='Palette')
 for p,i in zip(o.data.polygons,idx):
  for li in p.loop_indices:uv.data[li].uv=((i+.5)/16,.5)
 o.data.materials.clear();o.data.materials.append(merged)
bpy.ops.export_scene.gltf(filepath=str(D/'MC9-Covenant.glb'),use_selection=True,export_yup=True,export_animations=True,export_animation_mode='SCENE')
for o,idx in saved:
 o.data.materials.clear()
 for m in MS:o.data.materials.append(m)
 for p,i in zip(o.data.polygons,idx):p.material_index=i
stats['game_material_primitives']=len(saved)
(D/'geometry.json').write_text(json.dumps(stats,indent=2)+'\n')

def aim(o,p,t):
 o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
def stage(n,d,p,t):
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);aim(o,p,t);return o
for n,p,e,w,colour in [('broad cold skylight',(1,-8,10),2400,7,(.89,.94,1)),('left fill',(-7,-2,5.9),1350,7,(.91,.98,1)),('rear edge',(5,7,9),3200,6,(1,.84,.69)),('low soft fill',(4,-4,1),180,5,(.75,.88,1))]:
 l=bpy.data.lights.new(n,'AREA');l.energy=e;l.size=w;l.color=colour;stage(n,l,p,(0,-.6,3.0))
S.world=bpy.data.worlds.new('Neutral stage');S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[1].default_value=.25
S.render.engine='CYCLES';S.cycles.samples=18;S.cycles.use_denoising=False;S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
C={}
for n,p,t,sz in [('hero',(10,-15,7.8),(.20,-.67,3.15),13.9),('front',(0,-20,3.12),(.48,0,3.12),10.6),('side',(22,0,3.12),(0,-1.13,3.12),11.5),('rear',(0,20,3.12),(.44,0,3.12),10.6)]:
 d=bpy.data.cameras.new(n);o=stage(n,d,p,t);d.type='ORTHO';d.ortho_scale=sz;C[n]=o
S.camera=C['hero'];S.render.resolution_x=1210;S.render.resolution_y=840;S.render.resolution_percentage=100
bpy.ops.wm.save_as_mainfile(filepath=str(D/'MC9-Covenant.blend'),compress=True)
for n,c in C.items():
 S.camera=c;S.render.resolution_percentage=100 if n=='hero' else 56
 if n!='hero':S.cycles.samples=10
 S.render.filepath=str(D/(n+'.png'));bpy.ops.render.render(write_still=True)
