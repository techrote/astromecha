import bpy as b,sys,json
from pathlib import Path
from mathutils import Vector
k=sys.argv[-1];s=b.context.scene; O=[s.objects['ActorRoot'],*s.objects['ActorRoot'].children_recursive]
records=[]
for f in [1,15,37,58,72]:
 s.frame_set(f); b.context.view_layer.update()
 records.append({o.name:[[float(v) for v in r] for r in o.matrix_world] for o in O})
def action(a):
 return [(f.data_path,f.array_index,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves]
r={'poses':records,'actions':{a.name:action(a) for a in b.data.actions},'actormeshes':len([o for o in O if o.type=='MESH' and not o.hide_render]),'new_meshes':len([o for o in O if o.type=='MESH'])}
Path(k+'-custody.json').write_text(json.dumps(r,separators=(',',':'))+'\n')
