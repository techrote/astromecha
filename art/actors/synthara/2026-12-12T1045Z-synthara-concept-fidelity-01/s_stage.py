exec(open('common.py').read())
p='Retained pressure spine'
for o in list(s.objects):
 if o.name.startswith(('Glazed dark teal canopy','Scalloped upper ceramic carapace','Closed lower nacre skirt','Seated nacre ventilation louver','Ceramic witness bead')):
  o.hide_render=True;o.hide_set(True)
visor(p,0,(1.87,1.29),.06,.94,.46,.57,purple,gold,white)
flat('Angular crowned cockpit brow',p,[(-.63,1.23,.93),(.63,1.23,.93),(.48,.96,1.12),(-.48,.96,1.12)],(0,.5,1),.14,white)
box('Violet pilot package lamp',p,(0,1.88,.12),(.324,.066,.091),violet,.021)
bell('Broad central exposed belly bell','Bell_pitch',(0,-.02,-.60),.61,gold,amber)
for h,x in [('L',-1),('R',1)]:
 sh=h+'_shell_hinge';ep=h+'_elbow';up=h+'_shoulder'; lo='Detach_'+h+'_undershell'
 def Q(x0,y,z):return (x*x0,y,z)
 flat('Ivory cut ceramic flank',sh,[Q(.76,.94,.39),Q(.93,.56,1.07),Q(1.14,-.32,1.21),Q(1.58,-.75,.99),Q(1.75,-.44,.49),Q(1.69,.52,.29)],(x*.78,.1,.71),.24,white,.048)
 flat('Thin teal lower enamel shard',sh,[Q(1.11,.80,.33),Q(1.37,.77,.66),Q(1.73,.27,.71),Q(1.82,-.34,.59),Q(1.70,-.53,.41),Q(1.50,.36,.27)],(x,.58,.1),.055,teal,.021)
 hose('Articulated gold shell bumper',sh,[Q(.94,.81,.58),Q(1.09,.52,1.13),Q(1.37,-.31,1.19),Q(1.73,-.68,.88)],gold,.047)
 for y,z in [(-.60,.76),(-.30,.90),(.35,.74)]:
  cyl('Ceramic captive bolt',sh,Q(1.63,y,z),Q(1.68,y,z),.046,bare,.007)
 box('Segmented lower tool armor',up,Q(1.56,1.00,-.27),(.58,.55,.49),black,.073)
 box('Ivory working wrist cover',ep,Q(1.77,1.54,-.38),(.43,.48,.32),white,.047,(0,x*.17,-x*.20))
 hose('Warm arm harness',up,[Q(1.37,.77,.02),Q(1.72,.90,.005),Q(1.86,1.28,-.24)],gold,.042)
 for j in range(4):
  y=-.65+j*.31;z=-.38+(j%2)*.06
  cyl('Visible amethyst growth assembly',lo,Q(1.18,y,z),Q(1.64+(j%2)*.09,y+.16,z-.37),.122+(j%2)*.027,violet,.014,5,r2=.035)
  cyl('Sealed growth channel footing',lo,Q(1.12,y,z+.08),Q(1.29,y+.03,z-.14),.154,black,.008,10)
 for j in range(3):box('Small amber guide lamp',ep,Q(1.96,1.44+.11*j,-.37),(.04,.058,.076),amber,.009)
# Folded dish is already articulated; give its mast a heavier insulating saddle.
mast='Detach_dorsal_flower'
cyl('Dorsal flower base',mast,(0,-.92,1.12),(0,-.92,1.34),.20,gold,.018)
for j in range(3):
 cyl('Rear elevated array antenna',p,(.64+j*.12,-.86+j*.10,1.02),(.73+j*.12,-.96+j*.10,1.43+.12*j),.026,black,.004)
exec(open("detail.py").read())
# New chevron trim and mechanical metal in the otherwise smooth roof.
for hand,x in [('L',-1),('R',1)]:
 parent=hand+'_shell_hinge'
 panelbreak(parent,x*1.57,-.67,.72,x)
 for j in range(3):
  q=(x*(1.17+.17*j),.56-.112*j,.91+.027*j)
  cyl('Inlaid gold circuit stud',parent,q,(q[0],q[1],q[2]+.068),.040,gold,.004,10)
  box('Gasket-backed ceramic key',parent,(x*(1.36+.11*j),.45-.15*j,.93),(.108,.18,.047),black,.010)
canopy_reflections(p,1.78,.30,.39,mat('Smoked purple glass edge',(.066,.035,.118),None,.50,.17))

finish('synthara',(-6.7,9.1,3.45),(0,11.0,1.65),(-10,.8,1.1))
