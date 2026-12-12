import bpy,math,json,pathlib
from mathutils import Matrix,Vector
s=bpy.context.scene
s.frame_set(1)
bpy.context.view_layer.update()
p=pathlib.Path.cwd()
actor=bpy.data.collections['01 Actor A · coring']
sp=bpy.data.objects['PressureSpine']
original=list(actor.all_objects)
frames=(1,24,48,72,96)
def witnesses():
 ans={}
 for f in frames:
  s.frame_set(f);bpy.context.view_layer.update()
  ans[f]={o.name:tuple(v for r in o.matrix_world for v in r) for o in original}
 s.frame_set(1);bpy.context.view_layer.update()
 return ans
base=witnesses()
def aabb(objects):
 values=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
 return [[round(fn(v[i] for v in values),4) for i in range(3)] for fn in (min,max)]
arcs=[o for o in original if o.type=='MESH' and o.parent and o.parent.name.startswith('Detach_RingArc_') and not o.hide_render]
supports=[o for o in original if o.type=='MESH' and o.parent and o.parent.name=='RingCarrier' and not o.hide_render]
bs=aabb(arcs)
t=Matrix.Translation((0,0,.13))
w=t@Matrix.Diagonal((.82,1,.82,1))@t.inverted()
for o in arcs+supports:
 o.data=o.data.copy()
 tweak=w
 if o.name.startswith('Cast ochre ring yoke'):
  radial=o.matrix_world.translation-Vector((0,o.matrix_world.translation.y,.13))
  tweak=Matrix.Translation(-.13*radial.normalized())@w
 o.data.transform(o.matrix_world.inverted()@tweak@o.matrix_world)
 o.data.update()
def box(n,x,dim,mat,bevel=.025,rot=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=x,rotation=(0,0,rot))
 o=bpy.context.object;o.name=n
 for v in o.data.vertices:
  for i in range(3):v.co[i]*=dim[i]
 o.data.materials.append(bpy.data.materials[mat])
 md=o.modifiers.new('Cast bevel','BEVEL');md.width=bevel;md.segments=2
 o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
 if actor not in o.users_collection:
  for old in list(o.users_collection):old.objects.unlink(o)
  actor.objects.link(o)
 bpy.context.view_layer.update()
 world=o.matrix_world.copy()
 o.parent=sp;bpy.context.view_layer.update();o.matrix_world=world
 return o
for k in (-1,1):
 box('Cast drive-bus flank housing',(k*.95,-.6,.19),(.37,.96,.58),'Patinated deep enamel',.065)
 box('Bevelled ochre bulkhead strike frame',(k*1.15,-.63,.20),(.13,.68,.46),'Oxidized safety metal',.036)
 box('Recessed slate drive-box face',(k*1.226,-.64,.20),(.055,.49,.31),'Oily gunmetal',.025)
 for y in (-.78,-.69,-.6,-.51):
  box('Drive-box vertical fin',(k*1.26,y,.215),(.05,.025,.24),'Machined grey',.008)
 box('Drive-box blue telltale',(k*1.265,-.78,.32),(.023,.064,.037),'Aqua lamp core',.006)
 box('Segmented shoulder panel return',(k*.87,-.32,.345),(.19,.28,.32),'Worn ivory ceramic',.035)
 box('Dark rim sensor jaw',(k*.712,1.48,.24),(.27,.23,.43),'Oily gunmetal',.036,k*.14)
 box('Blue pressure sensor channel',(k*.71,1.605,.26),(.105,.027,.285),'Polar survey glazing',.01,k*.14)
 for j in (-1,1):
  box('Sensor channel safety clamp',(k*.712,1.624,.235+j*.15),(.174,.06,.031),'Oxidized safety metal',.011,k*.14)
bpy.context.view_layer.update()
now=witnesses()
assert now==base
result={'source_frame':1,'matrix_frames':frames,'original_nodes_preserved':len(original),'ring_meshes_rescaled':len(arcs),'carrier_strut_meshes_rescaled':len(supports),'ring_bounds_before':bs,'ring_bounds_after':aabb(arcs),'new_parts':len(actor.all_objects)-len(original),'ops':'X/Z radial mesh-only scale 0.82 about z=0.13, Y fixed; decorative yokes centered 0.13 m inward'}
(p/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
s.camera=bpy.data.objects['asterion review-hero']
bpy.ops.wm.save_as_mainfile(filepath=str(p/'pathfinder-collar-refine.blend'),compress=True)
s.render.resolution_percentage=60;s.cycles.samples=24;s.render.threads_mode='FIXED';s.render.threads=4
for phase in ('hero','front','side'):
 s.camera=bpy.data.objects['asterion review-'+phase]
 s.render.filepath=str(p/(phase+'.png'))
 bpy.ops.render.render(write_still=True)
