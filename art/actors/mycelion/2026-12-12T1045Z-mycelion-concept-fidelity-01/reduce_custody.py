import json
from pathlib import Path
for n in ['vellen','asterion','mycelion','synthara']:
 a,b=[json.load(open(n+'-'+q+'-custody.json')) for q in ['base','draft']]
 assert a['actions']==b['actions']
 for x,y in zip(a['poses'],b['poses']):
  assert all(y[k]==v for k,v in x.items())
 r={'sample_frames':[1,15,37,58,72],'retained_actor_nodes_with_bit_exact_world_matrices':len(a['poses'][0]),'exact_action_curves':len(a['actions']),'visible_mesh_nodes_before':a['actormeshes'],'visible_mesh_nodes_after':b['actormeshes'],'full_clearance_pass':False,'runtime_asset_export':False}
 Path(n+'-verification.json').write_text(json.dumps(r,indent=2)+'\n');print(n,r)
