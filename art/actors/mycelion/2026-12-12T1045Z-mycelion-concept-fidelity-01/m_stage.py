exec(open('common.py').read())
p='PressureNodeSpine';rng=random.Random(4029)
for o in list(s.objects):
 if o.name.startswith(('Faceted overworn tessera','Crown armor low lip','Bone leading socket shell','Cluster load-bearing kernel')):
  o.hide_render=True;o.hide_set(True)
gus=mat('Dense black tesselated alloy',(.012,.014,.015),(.078,.093,.10),.62)
# Long bright spindle mask caught at the front; low discrete amber eyes underneath.
for x in [-1,1]:
 flat('Raked ceramic sensor cheek',p,[(x*.16,1.67,.27),(x*.51,1.62,.40),(x*.81,1.28,.89),(x*.69,.57,1.17),(x*.30,.66,1.24),(x*.08,1.15,.86)],(x*.4,.62,.77),.15,white,.023)
 for j in range(3):
  a=(x*(.21+j*.16),1.56-j*.112,.37+j*.11)
  cyl('Separate amber sensor cell',p,a,(a[0],a[1]+.076,a[2]),.086-j*.010,amber,.008,12)
for a0,b0,r,m0 in [((0,1.33,.42),(0,1.58,.42),.242,black),((0,1.55,.42),(0,1.64,.42),.18,gold),((0,1.63,.42),(0,1.70,.42),.13,amber)]:
 cyl('Deep stacked central eye',p,a0,b0,r,m0,verts=24)
for hand,x,pods in [('L',-1,('ClusterTrim_01','ClusterTrim_03')),('R',1,('ClusterTrim_04','ClusterTrim_02'))]:
 q,r=pods
 flat('Broad fractured teal pauldron',r,[(x*.76,-.03,1.04),(x*1.29,-.91,1.46),(x*2.14,-.87,1.44),(x*2.34,-.57,1.04),(x*1.89,.24,.78),(x*1.32,.39,.83)],(x*.61,0,.85),.14,teal,.032)
 flat('Detached sharp ventral shape',q,[(x*.76,.81,.03),(x*1.45,.56,.07),(x*1.89,.35,-.35),(x*1.81,.45,-1.04),(x*1.25,.93,-.74),(x*.97,1.03,-.44)],(x*.73,.64,.16),.12,white)
 flat('Degraded outer ceramic shard',q,[(x*1.85,1.31,.4),(x*2.13,1.10,.66),(x*2.34,.46,.82),(x*2.23,.27,.15),(x*1.96,.52,-.20)],(x*.68,.63,.28),.14,white)
 bell('Short armored embedded attitude bell',q,(x*1.09,.73,-.49),.29,gus,amber)
 hose('Amber load-line',r,[(x*1.2,-1.05,.65),(x*1.85,-1.04,.81),(x*2.16,-.77,.53)],gold,.039)
 for j in range(20):
  zz=.29+rng.uniform(-.18,.35);yy=-.6+rng.uniform(-.57,.65);xx=x*(1.01+rng.uniform(.14,.78))
  box('Fragmented cuboidal lattice node',r,(xx,yy,zz),tuple(rng.uniform(.065,.18) for _ in range(3)),gus if (j%4) else gold,.011,tuple(rng.uniform(-.45,.45) for _ in range(3)))
 for j in range(4):
  box('Pinpoint bridge indicator',q,(x*(1.58+.085*j),1.10,-.18+j*.045),(.062,.055,.057),amber,.008)
q='Detach_ExchangePod'
for dx in [-.53,-.26]:
 box('Wide asymmetric salvage bow rail',q,(dx,2.02,-.47),(.19,1.1,.24),black,.04)
 for j in range(4):
  box('Hardened tool panel',q,(dx,1.66+j*.22,-.345),(.22,.14,.081),steel,.017)
 box('Internal work tip',q,(dx,2.57,-.46),(.113,.05,.085),amber,.009)
exec(open("detail.py").read())
for hand,side,parent in [('L',-1,'ClusterTrim_03'),('R',1,'ClusterTrim_02')]:
 for j in range(9):
  x=side*(1.23+.095*j);y=-.10+.053*j;z=.91+.044*j
  cyl('Segmented amber dorsal bus coupler',parent,(x,y,z),(x,y+.084,z),.042,black,.006,10)
  cyl('Separate bright coupler pin',parent,(x,y+.079,z),(x,y+.104,z),.019,amber,.005,8)
 for j in range(4):
  cyl('Hardpoint armored stud',parent,(side*(1.59+.11*j),-.27+.05*j,1.11),(side*(1.59+.11*j),-.27+.05*j,1.145),.034,bare,.004,8)
 for j in range(3):
  v=(side*(.27+.12*j),1.76-.11*j,.46+.105*j)
  cyl('Inset secondary railed sensor',p,v,(v[0],v[1]+.058,v[2]),.039,black,.003,9)
  cyl('Sensor point',p,(v[0],v[1]+.058,v[2]),(v[0],v[1]+.077,v[2]),.024,amber,.004,9)

finish('mycelion',(-6.1,9.15,3.45),(0,11,1.55),(-11,1.1,1.05))
