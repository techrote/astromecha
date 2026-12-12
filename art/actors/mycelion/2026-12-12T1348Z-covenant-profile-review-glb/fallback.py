import json,struct,copy,hashlib
from pathlib import Path
import bpy
s=bpy.context.scene
before=Path('before.glb').read_bytes(); n=struct.unpack_from('<I',before,12)[0]; tail=before[20+n:]
j=json.loads(before[20:20+n]); original=copy.deepcopy(j);w={}
for mat in j['materials']:
 src=bpy.data.materials.get(mat['name'])
 if not src or not src.node_tree: continue
 p=next((x for x in src.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
 if not p: continue
 q=p.inputs['Base Color']
 if len(q.links)!=1 or q.links[0].from_node.type!='VALTORGB':continue
 m=mat.setdefault('pbrMetallicRoughness',{})
 if 'baseColorFactor' in m or 'baseColorTexture' in m:continue
 v=list(q.links[0].from_node.color_ramp.evaluate(0.5));m['baseColorFactor']=v;w[mat['name']]=v
assert len(w)==7
assert {k:v for k,v in j.items() if k!='materials'}=={k:v for k,v in original.items() if k!='materials'}
p=json.dumps(j,separators=(',',':')).encode();p+=b' '*(-len(p)%4)
out=before[:8]+struct.pack('<II',20+len(p)+len(tail),len(p))+before[16:20]+p+tail
Path('fallback.glb').write_bytes(out)
Path('patch.json').write_text(json.dumps(dict(changed=w,sha_before=hashlib.sha256(before).hexdigest(),sha_after=hashlib.sha256(out).hexdigest(),unchanged_bin_sha=hashlib.sha256(tail).hexdigest()),indent=2)+'\n')
s.frame_set(1);s.render.film_transparent=True;s.render.resolution_percentage=30;s.cycles.samples=12
cams={i:bpy.data.objects['mycelion review-'+i] for i in ('hero','side')}
def render(tag):
 for k,cam in cams.items():
  s.camera=cam;s.render.filepath=str(Path(k+'-'+tag+'.png').resolve());bpy.ops.render.render(write_still=True)
render('source')
for i,o in enumerate(list(s.objects)):
 if o.type not in ('CAMERA','LIGHT'):
  o.name=f'ORIG_{i:03d}_'+o.name;o.hide_render=True
names={o.name for o in bpy.data.objects}
for tag in ('before','fallback'):
 bpy.ops.import_scene.gltf(filepath=str(Path(tag+'.glb').resolve())); s.frame_set(1);bpy.context.view_layer.update()
 render(tag)
 for o in list(bpy.data.objects):
  if o.name not in names:bpy.data.objects.remove(o,do_unlink=True)
