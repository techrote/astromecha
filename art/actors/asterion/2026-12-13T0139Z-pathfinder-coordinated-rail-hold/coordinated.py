import bpy as b, json, hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
p=Path('donor.blend').read_bytes()
assert hashlib.sha1(('blob %d\0'%len(p)).encode()+p).hexdigest()=='bde51f6ebc2d29483fb5c109a1f2acba5626eb9f'
s=b.context.scene;s.frame_set(1)
k=b.data.objects['Service_Keeper_RingArc01'];rail=b.data.objects['Front pale marbled rim rail']
arc='Closed ivory ring segment';mate='Independent carrier strut'
k.location=Vector(k['rest_loc_local_xyz'])
travel=Vector(k['release_loc_local_xyz'])-k.location
if k.parent:travel=k.parent.matrix_world.to_3x3()@travel
b.context.view_layer.update();dg=b.context.evaluated_depsgraph_get()
def mesh(o):
    q=o.evaluated_get(dg);m=q.to_mesh();m.calc_loop_triangles()
    v=[q.matrix_world@x.co for x in m.vertices];f=[tuple(x.vertices) for x in m.loop_triangles]
    q.to_mesh_clear();return v,f
def tree(g,o=None):
    v,f=g
    return BVHTree.FromPolygons(v if o is None else [x+o for x in v],f,all_triangles=True)
def box(v):
    return ([min(x[i] for x in v) for i in range(3)],[max(x[i] for x in v) for i in range(3)])
moving=[o for o in [k,*k.children_recursive] if o.type=='MESH' and not o.hide_render];assert len(moving)==1
kg,rg=mesh(moving[0]),mesh(rail)
lo,hi=map(Vector,box(kg[0]+[v+travel for v in kg[0]]+rg[0]))
lo-=Vector((.13,)*3);hi+=Vector((.13,)*3)
fixed={}
for o in s.objects:
    if o in moving or o==rail or o.type!='MESH' or o.hide_render:continue
    g=mesh(o)
    if not g[0]:continue
    l,h=box(g[0])
    if all(l[i]<=hi[i] and lo[i]<=h[i] for i in range(3)):fixed[o.name]=tree(g)
K=tree(kg);R=tree(rg);zero=Vector((0,0,0))
def contacts(t):
    return {n for n,q in fixed.items() if t.overlap(q)}
def keeper(p,r):
    t=tree(kg,p); c=contacts(t)
    if t.overlap(r):c.add(rail.name)
    return c
def classify(seq):
    new=set.union(*seq)-seq[0]; reentry=set()
    for nm in set.union(*seq):
        ind=[i for i,x in enumerate(seq) if nm in x]
        if len(ind)!=ind[-1]-ind[0]+1:reentry.add(nm)
    return dict(initial=sorted(seq[0]),new=sorted(new),reentry=sorted(reentry),tail=sorted(seq[-1]),arc_samples=sum(arc in x for x in seq),rail_samples=sum(rail.name in x for x in seq))
base=classify([keeper(travel*(j/240),R) for j in range(241)])
assert (base['arc_samples'],base['rail_samples'])==(121,202),base
directions=[Vector(x) for x in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))]
ret=[d*z for d in directions for z in (.03,.09)]
nudges=[zero]+[d*z for d in (directions[0],directions[1],directions[4],directions[5]) for z in (.02,.06,.10)]
def seg(a,b,n):return [a.lerp(b,j/n) for j in range(1,n+1)]
out=[]
for q in ret:
    slide=[zero]+seg(zero,q,24)
    rtrees=[tree(rg,p) for p in slide]
    rail_seq=[contacts(t)|({k.name} if t.overlap(K) else set()) for t in rtrees]
    rr=classify(rail_seq);parked=rtrees[-1]
    kp=[keeper(zero,t) for t in rtrees]
    for v in nudges:
        kp2=kp+[keeper(p,parked) for p in seg(zero,v,24)+seg(v,v+travel,96)+seg(v+travel,travel,24)]
        kk=classify(kp2)
        extra=(set(kk['new'])|set(kk['reentry'])|set(kk['tail']))-{mate}
        ok=not (rr['new'] or rr['reentry'] or extra)
        out.append(dict(rail=list(q),nudge=list(v),rail_sweep=rr,keeper=kk,extra=sorted(extra),eligible=ok))
best=min(out,key=lambda x:(not x['eligible'],len(x['extra']),len(x['rail_sweep']['new']),x['keeper']['arc_samples']+x['keeper']['rail_samples']))
result=dict(control=base,fixed_meshes=len(fixed),trials=len(out),eligible=sum(p['eligible'] for p in out),best=best,results=out)
Path('results.json').write_text(json.dumps(result,indent=2)+'\n')
print('RESULT',result['trials'],result['eligible'],best)
# Matched fine follow-through for the non-nudged rail helper.
q=Vector((0,-.09,0))
rpark=tree(rg,q)
rail_fine=classify([contacts(t)|({k.name} if t.overlap(K) else set()) for t in
    [tree(rg,pos) for pos in [zero]+seg(zero,q,360)]])
keeper_fine=classify([keeper(travel*(j/240),rpark) for j in range(241)])
# Full visible mesh pool, after keeper release: verify former arc exit did not regress.
k.location=Vector(k['release_loc_local_xyz']);b.context.view_layer.update();dg=b.context.evaluated_depsgraph_get()
ring=b.data.objects['Detach_RingArc_01']
ring_parts=[o for o in ring.children_recursive if o.type=='MESH' and not o.hide_render]
ring_data=[(o.name,mesh(o)) for o in ring_parts]
fixed_all=[(o.name,mesh(o)) for o in s.objects if o.type=='MESH' and not o.hide_render and o not in ring_parts]
def arc_test(p):
    fs=[(n,tree(g,p if n==rail.name else None)) for n,g in fixed_all]
    dv=Vector((1,0,1)).normalized()
    occupied=[]
    for j in range(241):
        movers=[(n,tree(g,dv*(j*.00025))) for n,g in ring_data]
        hits=sorted((n,m) for n,t in movers for m,u in fs if t.overlap(u))
        if hits:occupied.append(dict(index=j,contacts=hits))
    return occupied
control=arc_test(zero); test=arc_test(q)
assert not control,control[:1]
fine=dict(rail_90mm=rail_fine,keeper_matched_241=keeper_fine,arc_fixed=len(fixed_all),arc_moving=len(ring_data),arc_steps=241,arc_base_occupied=control,arc_parked_occupied=test)
Path('fine.json').write_text(json.dumps(fine,indent=2)+'\n')
print('FINE',rail_fine,keeper_fine,len(control),len(test))
