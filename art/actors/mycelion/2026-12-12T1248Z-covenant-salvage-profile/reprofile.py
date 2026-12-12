exec(open('common.py').read().split("black=mat")[0])
exec("def make"+open('common.py').read().split("def make")[1].split("def vis")[0])
root=M['ActorRoot']; all0=[root,*root.children_recursive]; frames=(1,15,37,58,72)
def mats():
 out=[]
 for f in frames:
  s.frame_set(f);b.context.view_layer.update()
  out.append({o.name:([list(r) for r in o.matrix_world],o.parent.name if o.parent else None) for o in all0})
 return out
source=mats();s.frame_set(1);b.context.view_layer.update()
picks=[o for o in all0 if o.name.startswith('Broad fractured teal pauldron')]
def transform(o,f):
 m=o.matrix_world.copy(); inv=m.inverted(); before=[m@v.co for v in o.data.vertices]
 for v,w in zip(o.data.vertices,before):v.co=inv@Vector(f(w))
 o.data.update()
 after=[m@v.co for v in o.data.vertices]; return (before,after)
def span(v,i):return max(w[i] for w in v)-min(w[i] for w in v)
assert len(picks)==2
receipt={}
for o in picks:
 sign=-1 if sum((o.matrix_world@v.co).x for v in o.data.vertices)<0 else 1
 fac=.81 if sign<0 else .86
 before,after=transform(o,lambda a:(sign*.85+(a.x-sign*.85)*fac, -.39+(a.y+.39)*.91, .89+(a.z-.89)*.78))
 receipt[o.name]={'span_before':[span(before,i) for i in range(3)],'span_after':[span(after,i) for i in range(3)],'parent':o.parent.name}
p='Detach_ExchangePod'
drivers=[o for o in M if o.parent and o.parent.name==p and o.name.startswith(('Wide asymmetric salvage bow rail','Hardened tool panel','Internal work tip'))]
assert len(drivers)==12
for o in drivers:
 transform(o,lambda v:(-.42+(v.x+.42)*1.15,1.48+(v.y-1.48)*1.28,v.z))
steel=b.data.materials['Cobalt slate steel'];white=b.data.materials['Worn ivory ceramic'];amber=b.data.materials['Warm lamp core']
for i in range(5):
 y=1.69+.187*i
 flat('Asymmetric closed salvage rail jacket',p,[(-.77,y-.08,-.45),(-.68,y-.102,-.29),(-.54,y-.07,-.258),(-.51,y+.064,-.27),(-.66,y+.085,-.42)],(-1,0,1),.063,white,.012)
 if i in (0,2,4): box('Offset service-cell recess',p,(-.751,y,-.402),(.069,.12,.062),steel,.01);box('Recessed rail pin light',p,(-.790,y,-.399),(.022,.05,.029),amber,.003)
for i in range(3):box('Outer load spine ferrule',p,(-.574,2.64+i*.078,-.473),(.37,.043,.18),steel,.009)
assert source==mats()
s.frame_set(1);s.camera=M['mycelion review-hero']
s.cycles.samples=24;s.render.resolution_percentage=50;s.render.threads_mode='FIXED';s.render.threads=4
out=Path('covenant-profile.blend').absolute();b.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
note={'pauldrons':receipt,'same_matrices_across_five_frames':len(all0),'original_actions':len(b.data.actions),'original_rail_parts':len(drivers),'new_pod_children':len(parts),'new_pod_names':[o.name for o in parts]}
Path('profile-receipt.json').write_text(json.dumps(note,indent=2)+'\n')
for name in ('front','hero','side'):
 s.camera=M['mycelion review-'+name];s.render.filepath=str(Path('profile-'+name+'.png').absolute());b.ops.render.render(write_still=True)
