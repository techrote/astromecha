"""GLB node-ownership witness; never mutates the file or calls gameplay."""
import sys, struct, json
b=open(sys.argv[1],'rb').read()
magic,ver,sz,n,kind=struct.unpack_from('<4s4I',b)
assert magic==b'glTF' and ver==2 and sz==len(b) and kind==0x4e4f534a
g=json.loads(b[20:20+n])
nodes=g['nodes']
names={v['name']:i for i,v in enumerate(nodes)}
def graph():
 p={}
 for i,j in enumerate(nodes):
  for k in j.get('children',[]):
   assert k not in p
   p[k]=i
 return p
def owned(p,k,i):
 seen=set()
 while k in p:
  assert k not in seen
  seen.add(k)
  k=p[k]
  if k==i:return True
 return False
p=graph()
actor, mount, tool, muzzle, marker=map(names.__getitem__,('ActorRoot','Mount_L_payload','Detach_L_tool','HP_tool_muzzle','HP_tool_mount'))
assert p[tool]==mount and p[muzzle]==tool and p[marker]==mount
assert owned(p,mount,actor)
hits=[v['name'] for v in nodes if v['name'].startswith('HP_tool_muzzle')]
assert hits==['HP_tool_muzzle']
assert owned(p,muzzle,actor)
print('Mounted: muzzle belongs to the detachable tool; permanent mount marker belongs to hull mount.')
p.pop(tool)
assert not owned(p,muzzle,actor) and owned(p,marker,actor) and owned(p,muzzle,tool)
print('Detached: hull loses muzzle; retained detached muzzle must not authorize a shot.')
# Negative: common stale-reference bug in a global by-name lookup after detachment.
assert names['HP_tool_muzzle']==muzzle and not owned(p,muzzle,actor)
print('Negative detected: global lookup still finds the dropped muzzle.')
p[tool]=mount
assert owned(p,muzzle,actor)
print('Re-seated same module: hierarchy proof passes again; substitute payload not certified.')
