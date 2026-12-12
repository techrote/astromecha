import bpy as b,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene; s.frame_set(1); b.context.view_layer.update(); M=b.data.objects
stop=M['Carrier machined stop']; arc=M['Detach_RingArc_01']; held=stop.matrix_world.copy(); old_parent=stop.parent
assert old_parent and stop.animation_data is None
P=[o for o in arc.children_recursive if o.type=='MESH' and not o.hide_render]
others=[o for o in s.objects if o.type=='MESH' and not o.hide_render and o not in P and o!=stop]
def B(o,offset=Vector()):
 d=b.context.evaluated_depsgraph_get();m=o.evaluated_get(d);mesh=m.to_mesh()
 tree=BVHTree.FromPolygons([m.matrix_world@v.co+offset for v in mesh.vertices],[tuple(f.vertices) for f in mesh.polygons]);m.to_mesh_clear();return tree
fixed={o.name:B(o) for o in others}
a0={o.name:B(o) for o in P}
locked=B(stop); witnesses=lambda t,g:sorted(k for k,v in g.items() if t.overlap(v))
common={**fixed,**a0}; at_rest=set(witnesses(locked,common)); opened=Vector((0,.10,0))
release=[witnesses(B(stop,opened*i/20),common) for i in range(21)]
new=set().union(*release)-at_rest
assert not new,new
direction=Vector((1,0,1)).normalized()
def sweep(g, delta):
 return sorted((o.name,n) for o in P for n in witnesses(B(o,delta),g))
open_tree=B(stop,opened)
route=[sweep({**fixed,stop.name:open_tree},direction*i*.005) for i in range(251)]
assert not any(route[20:])
inward=sweep({**fixed,stop.name:open_tree},-direction*.2);assert inward
keeper=b.data.objects.new('Service_Keeper_RingArc01',None);s.collection.objects.link(keeper);keeper.parent=old_parent
keeper.matrix_world=held; b.context.view_layer.update(); stop.parent=keeper;stop.matrix_world=held; b.context.view_layer.update()
rest=keeper.location.copy(); delta_local=keeper.matrix_world.to_translation(); w=keeper.matrix_world.copy();w.translation+=opened;keeper.matrix_world=w;b.context.view_layer.update()
assert (stop.matrix_world.translation-held.translation-opened).length<1e-5
release_location=list(keeper.location)
keeper.location=rest;b.context.view_layer.update();assert max(abs(a-z) for u,v in zip(stop.matrix_world,held) for a,z in zip(u,v))<1e-5
keeper['release_loc_local_xyz']=release_location
keeper['rest_loc_local_xyz']=list(rest)
keeper['service_note']='Translate toward release_loc_local_xyz before moving Arc 01 outward. Keeper remains attached to original carrier hierarchy.'
r={'test':'static triangle surface intersection, no containment or physics','world_retraction':[0,.10,0],'keeper_release_sampled_steps':21,'keeper_initial_contacts':sorted(at_rest),'keeper_new_contact_names':sorted(new),'keeper_remaining_contact_names':release[-1], 'arc_samples':251,'arc_step_metres':.005,'arc_last_contact_metres':max(i for i,c in enumerate(route) if c)*.005,'arc_contacts_first_100mm':{i:v for i,v in enumerate(route[:21]) if v},'arc_inward_negative_control_pairs':len(inward),'original_action_count':len(b.data.actions)}
Path('keeper-stage.json').write_text(json.dumps(r,indent=2)+'\n'); b.ops.wm.save_as_mainfile(filepath=str(Path('pathfinder-keeper-draft.blend').absolute()),compress=True)
