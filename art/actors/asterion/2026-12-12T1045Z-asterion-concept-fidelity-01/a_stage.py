exec(open('common.py').read())
p='PressureSpine'; vis('Teal pressure canopy',False)
visor(p,0,(1.62,.96),-.06,.82,.53,.66,deep,gold,black)
flat('Armored ivory brow',p,[(-.64,1.06,.83),(.64,1.06,.83),(.63,.67,1.02),(-.63,.67,1.02)],(0,.6,.8),.15,white)
lampbank(p,(0,.80,1.10),.87,.27,amber)
box('Dual-pane camera pod','Sensor_yaw',(0,-.59,1.30),(.72,.42,.24),steel,.038)
for i in (-.22,.22):box('Aqua sensor lens','Sensor_yaw',(i,-.359,1.31),(.184,.022,.124),cyan,.018)
cloth=mat('Oxide-red fabric swatches',(.19,.012,.012),(.53,.083,.055),.05,.71)
for hand,x in [('L',-1),('R',1)]:
 flat('Fused-girder ivory shoulder face',p,[(x*.81,1.15,.34),(x*1.07,.82,.75),(x*1.35,-.32,.62),(x*1.38,-.74,.24),(x*1.22,.42,-.05),(x*.87,1.22,.07)],(x,.6,.15),.18,white,.042)
 box('Sill mounted avionics can',p,(x*.86,1.08,.09),(.36,.47,.54),steel,.075)
 box('Aqua side aperture',p,(x*.91,1.32,.13),(.197,.039,.318),cyan,.017)
 hose('Curved yellow cockpit scaffolding',p,[(x*.53,1.50,-.10),(x*.74,1.43,.29),(x*.79,.97,.87),(x*.84,.23,1.04),(x*1.01,-.47,.78)],gold,.052)
 for y,z in [(1.04,.40),(.60,.55),(-.34,.57)]:cyl('Paneled side fastener',p,(x*1.17,y,z),(x*1.24,y,z),.037,bare,.005)
 box('Lower hip armor',p,(x*.50,.25,-.55),(.57,.65,.48),steel,.042)
 bell('Dual belly impulse cup',hand+'_ThrusterPitch',(x*.57,-.37,-.55),.39,gold,cyan)
 box('Pennant bracket',p,(x*1.31,-.42,.43),(.092,.34,.10),gold)
 flat('Rigid cloth style witness; no insignia',p,[(x*1.396,-.63,.40),(x*1.4,-.19,.38),(x*1.506,-.16,-.63),(x*1.49,-.25,-.55),(x*1.509,-.36,-.84),(x*1.40,-.57,-.65)],(x,0,0),.012,cloth,.008)
# Individual outer rim yokes remain owned by their original arc, not the cab.
for j in range(4):
 for t in (.18,.49,.76):
  a=(j+t)*math.tau/4
  x,z=1.64*math.cos(a),.13+1.64*math.sin(a)
  q='Detach_RingArc_%02d'%(j+1)
  box('Cast ochre ring yoke',q,(x,-1.92,z),(.32,.44,.20),gold,.044,(0,-a,0))
  x,z=1.53*math.cos(a),.13+1.53*math.sin(a)
  box('Inboard teal band detail',q,(x,-1.68,z),(.21,.046,.065),teal,.007,(0,-a,0))
exec(open("detail.py").read())
panelbreak('PressureSpine',.93,.08,.65,1)
panelbreak('PressureSpine',-.93,.08,.65,-1)
for side in (-1,1):
 for i in range(4):
  box('Teal micro viewport',p,(side*(.80+i*.114),1.194-i*.05,.51),(.066,.031,.11),deep,.012)
 box('Drill interface armor',p,(side*.56,1.40,-.35),(.39,.16,.18),black,.03)
canopy_reflections(p,1.56,.06,.44,mat('Smoked teal oblique reflection',(.021,.075,.085),None,.49,.16))

finish('asterion',(-6.3,9.2,3.5),(0,11,1.4),(-11,.5,1.0))
