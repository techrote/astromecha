import bpy as b,sys
from pathlib import Path
from mathutils import Vector
n=sys.argv[-1];s=b.context.scene
for o in s.objects:
 if o.name.startswith(('Off-axis optical bevel sheen','Segmented amber dorsal bus coupler','Separate bright coupler pin','Rear elevated array antenna')):
  o.hide_render=True;o.hide_set(True)
 if n=='synthara' and o.parent and o.parent.name=='Bell_pitch' and o.type=='MESH' and not o.name.startswith('Broad central exposed belly bell'):
  # The huge rear disc isn't in the dossier’s MYR‑9 design. Keep its original rig and pivot as a rollback/authoring witness.
  o.hide_render=True;o.hide_set(True)
if n=='synthara':
 p=b.data.objects['Bell_pitch']; d=b.data.materials['Patinated deep enamel']; g=b.data.materials['Oxidized safety metal']
 for i,(a,z) in enumerate([(0,-.06),(.16,-.06),(.29,-.06)]):
  b.ops.mesh.primitive_cylinder_add(vertices=24,radius=.52-i*.072,depth=.17,location=(0,-1.58-a,z),rotation=(1.570796326,0,0));o=b.context.object;o.name='Lower-profile rear coupling pack '+str(i);o.data.materials.append(d if i!=1 else g)
  b.context.view_layer.update();w=o.matrix_world.copy();o.parent=p;b.context.view_layer.update();o.matrix_world=w
# Store the hero pose; correction scripts are reproducible on the editable draft.
s.camera=b.data.objects[n+' review-hero']
s.cycles.samples=48
b.ops.wm.save_as_mainfile(filepath=str(Path(n+'-fidelity.blend').resolve()),compress=True)
for phase in ('hero','front','side'):
 s.camera=b.data.objects[n+' review-'+phase];s.render.filepath=str(Path(n+'-review-'+phase+'.png').resolve());b.ops.render.render(write_still=True)
