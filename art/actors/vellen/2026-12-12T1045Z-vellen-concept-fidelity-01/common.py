import bpy as b, math, random, hashlib, json, sys
from mathutils import Vector, Matrix
from pathlib import Path
M=b.data.objects
s=b.context.scene
s.frame_set(1)
b.context.view_layer.update()
initial={o.name:(o.parent.name if o.parent else None, [list(r) for r in o.matrix_basis],o.animation_data.action.name if o.animation_data and o.animation_data.action else None) for o in s.objects}
parts=[]
def mat(n,dark,light=None,metal=0.6,rough=.43,em=None):
 a=b.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*(light or dark),1);g=a.node_tree;p=g.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*(light or dark),1)
 p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 if light:
  k=g.nodes.new('ShaderNodeTexNoise');k.inputs['Scale'].default_value=18;k.inputs['Detail'].default_value=4.0
  tc=g.nodes.new('ShaderNodeTexCoord');g.links.new(tc.outputs['Object'],k.inputs['Vector'])
  r=g.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.22;r.color_ramp.elements[0].color=(*dark,1);r.color_ramp.elements[1].position=.78;r.color_ramp.elements[1].color=(*light,1)
  g.links.new(k.outputs['Fac'],r.inputs['Fac']);g.links.new(r.outputs[0],p.inputs['Base Color'])
  bump=g.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.012;bump.inputs['Strength'].default_value=.23;g.links.new(k.outputs['Fac'],bump.inputs['Height']);g.links.new(bump.outputs[0],p.inputs['Normal'])
 if em:
  p.inputs['Emission Color'].default_value=(*em[0],1);p.inputs['Emission Strength'].default_value=em[1]
 return a
black=mat('Oily gunmetal',(.016,.017,.019),(.068,.09,.103),.68)
steel=mat('Cobalt slate steel',(.021,.03,.048),(.19,.22,.24),.68)
bare=mat('Chipped fastener steel',(.13,.139,.145),(.46,.48,.51),.78,.38)
white=mat('Worn ivory ceramic',(.21,.182,.135),(.85,.79,.66),.26)
gold=mat('Oxidized safety metal',(.11,.041,.005),(.66,.28,.025),.53)
orange=mat('Burnt warning paint',(.16,.037,.01),(.91,.21,.025),.33)
teal=mat('Patinated deep enamel',(.018,.064,.065),(.08,.33,.32),.55)
violet=mat('Purple conductor',(.15,.047,.32),None,.18,.3,((.49,.085,1),1.75))
amber=mat('Warm lamp core',(.45,.19,.03),None,.20,.25,((1,.35,.035),4))
cyan=mat('Aqua lamp core',(.04,.26,.24),None,.20,.3,((.08,.95,.81),3))
smoke=mat('Dark pressure glass',(.034,.020,.013),None,.36,.135,((.12,.039,.012),.18))
deep=mat('Deep blue pressure glass',(.014,.048,.065),None,.4,.13,((.02,.14,.28),.22))
purple=mat('Dark amethyst glass',(.079,.036,.16),None,.48,.125,((.25,.03,.55),.28))
def make(n,o,p,m):
 o.name=n
 if o.data and hasattr(o.data,'materials'):o.data.materials.append(m)
 pos=o.matrix_world.copy();o.parent=M[p] if isinstance(p,str) else p;b.context.view_layer.update();o.matrix_world=pos
 parts.append(o)
 return o
def soft(o,w=.02):
 if w:
  q=o.modifiers.new('Scaled mechanical edge breaks','BEVEL');q.width=w;q.segments=2
  o.modifiers.new('Weighted plane normals','WEIGHTED_NORMAL')
 return o
def box(n,p,c,d,m,w=.024,angles=(0,0,0)):
 b.ops.mesh.primitive_cube_add(size=1,location=c);o=b.context.object;o.dimensions=d
 b.ops.object.transform_apply(location=False,rotation=False,scale=True);o.rotation_euler=angles;b.context.view_layer.update()
 return soft(make(n,o,p,m),w)
def flat(n,p,points,normal,depth,m,w=.02):
 A=[Vector(v) for v in points];N=Vector(normal).normalized();B=[v-N*depth for v in A];e=len(A)
 faces=[tuple(range(e)),tuple(range(2*e-1,e-1,-1))]+[(i,(i+1)%e,(i+1)%e+e,i+e) for i in range(e)]
 x=b.data.meshes.new(n);x.from_pydata(A+B,[],faces);x.update()
 o=b.data.objects.new(n,x);s.collection.objects.link(o);return soft(make(n,o,p,m),w)
def cyl(n,p,a,c,r,m,w=.014,verts=16,r2=None):
 a=Vector(a);c=Vector(c);d=c-a
 b.ops.mesh.primitive_cone_add(vertices=verts,radius1=r,radius2=r if r2 is None else r2,depth=d.length,location=(a+c)*.5);o=b.context.object;o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); b.context.view_layer.update(); return soft(make(n,o,p,m),w)
def hose(n,p,points,m,r=.04):
 d=b.data.curves.new(n,'CURVE');d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=1;d.resolution_u=5
 q=d.splines.new('BEZIER');q.bezier_points.add(len(points)-1)
 for v,v0 in zip(q.bezier_points,points):v.co=v0;v.handle_left_type=v.handle_right_type='AUTO'
 o=b.data.objects.new(n,d);s.collection.objects.link(o);return make(n,o,p,m)
def bell(n,p,c,r,m,em):
 x,y,z=c
 for i,(za,zb,ra,rb,ma) in enumerate([(0,-.18,r*.73,r*.77,black),(-.18,-.36,r*.77,r,m),(-.34,-.415,r*1.02,r*1.04,bare)]):
  cyl(n+' collar '+str(i),p,(x,y,z+za),(x,y,z+zb),ra,ma,verts=24,r2=rb)
 for j in range(12):
  a=j*math.pi/6; co,si=math.cos(a),math.sin(a)
  cyl(n+' brace',p,(x+.72*r*co,y+.72*r*si,z-.12),(x+.94*r*co,y+.94*r*si,z-.37),.034,m,w=.005,verts=8)
 cyl(n+' recessed throat',p,(x,y,z-.395),(x,y,z-.429),r*.74,black,verts=24)
 cyl(n+' hot inner ring',p,(x,y,z-.429),(x,y,z-.441),r*.56,em,w=.006,verts=24)
def vis(n,flag):
 o=M.get(n)
 if o:o.hide_render=not flag;o.hide_set(not flag)
def visor(p,xc,ys,z0,z1,wtop,wbot,m,frame,seal):
 def base(xs):return [(xc-xs[0],ys[0],z0),(xc+xs[0],ys[0],z0),(xc+xs[1],ys[1],z1),(xc-xs[1],ys[1],z1)]
 a=[Vector(x) for x in base([wbot,wtop])]; normal=(a[1]-a[0]).cross(a[2]-a[0]).normalized()
 if normal.y<0:normal=-normal
 center=sum(a,Vector())/4
 flat('Faceted cockpit backing',p,a,normal,.090,seal,.028)
 inset=[center+(v-center)*.85+normal*.015 for v in a]
 flat('Single continuous pressure canopy',p,inset,normal,.022,m,.009)
 for i in range(4):
  va=a[i]+normal*.045;vb=a[(i+1)%4]+normal*.045
  cyl('Bolted outer canopy cage',p,va,vb,.043,frame,.006,10)
  for f in (.10,.87):
   u=va.lerp(vb,f)+normal*.025; cyl('Canopy fastener',p,u,u+normal*.038,.047,bare,.005,8)
 return a
def lampbank(p,c,w=.50,h=.42,em=amber):
 x,y,z=c;box('Four-cell housed attitude unit',p,(x,y,z),(w,.36,h),black,.064)
 for dx in [-w*.24,w*.24]:
  for dz in [-h*.23,h*.23]:
   box('Recess lamp holder',p,(x+dx,y+.154,z+dz),(w*.43,.09,h*.39),steel,.02)
   box('Inset lamp emitter',p,(x+dx,y+.200,z+dz),(w*.30,.016,h*.25),em,.014)
def framecheck(n):
 now={o.name:(o.parent.name if o.parent else None,[list(r) for r in o.matrix_basis], o.animation_data.action.name if o.animation_data and o.animation_data.action else None) for o in s.objects if o.name in initial}
 assert len(now)==len(initial)
 # Cameras/light rig may change for art checks only.
 mismatch=[k for k in initial if initial[k]!=now[k] and M[k].type not in ['CAMERA','LIGHT']]
 assert not mismatch,mismatch
 return {'base_objects':len(initial),'new_objects':len(parts),'base_actions':sum(v[2] is not None for v in initial.values()),'existing_actor_transforms_and_parents_exact':True,'checkpoint':n}
def finish(n,hero,front,side):
 info=framecheck(n)
 for which,pt in [('review-front',front),('review-side',side),('review-hero',hero)]:
  d=b.data.cameras.new(n+' '+which);o=b.data.objects.new(n+' '+which,d);s.collection.objects.link(o);o.location=pt
  o.rotation_euler=(Vector((0,.08,.05))-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=7.5 if n!='asterion' else 8.1
  s.camera=o
 s.render.resolution_x=1280;s.render.resolution_y=960;s.render.resolution_percentage=70
 s.cycles.samples=32;s.cycles.use_denoising=False;s.render.film_transparent=True
 s.view_settings.view_transform='AgX'
 for n0,pow0,pos,size in [('warm face key',780,(-3,5,6),4),('cold side',690,(5,-4,4),5),('belly bounce',235,(0,3,-3),3)]:
  d=b.data.lights.new(n0,'AREA');o=b.data.objects.new(n0,d);s.collection.objects.link(o);o.location=pos;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler();d.energy=pow0;d.shape='DISK';d.size=size
  if n0=='warm face key':d.color=(1,.85,.70)
  elif n0=='cold side':d.color=(.7,.83,1)
 sun=[o for o in s.objects if o.type=='LIGHT' and o.name not in ('warm face key','cold side','belly bounce')]
 for o in sun:o.hide_render=True
 b.ops.wm.save_as_mainfile(filepath=str(Path(n+'-fidelity.blend').resolve()),compress=True)
 for suffix in ('review-hero','review-front','review-side'):
  s.camera=M[n+' '+suffix];s.render.filepath=str(Path(n+'-'+suffix+'.png').resolve());b.ops.render.render(write_still=True)
 Path(n+'-receipt.json').write_text(json.dumps(info,indent=2)+'\n')
