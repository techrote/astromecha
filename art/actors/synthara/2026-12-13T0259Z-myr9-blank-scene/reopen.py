import bpy,json
from pathlib import Path
d=bpy.data
root=d.objects['MYR9_HIVEFRAME']; c=d.collections['MYR-9 experimental assembly']
assert d.objects['port_primary_socket'].parent.name=='port_wrist'
assert d.objects['starboard_primary_socket'].parent.name=='starboard_wrist'
assert d.objects['vectored_central_bell'].parent.name==root.name
assert d.objects['core_cassette'].parent.name==root.name
assert all(o.parent for o in c.objects if o.type=='MESH')
images=[i.filepath for i in d.images if i.source=='FILE' and not i.packed_file]
assert not images
Path('/tmp/synthara-0259/reopen.json').write_text(json.dumps({'status':'PASS','scope':'editable assembly reopen only','version':bpy.app.version_string,'meshes':sum(o.type=='MESH' for o in c.objects),'pivots':sum(o.type=='EMPTY' for o in c.objects),'external_images':images,'export_tested':False,'interference_tested':False},indent=2)+'\n')
