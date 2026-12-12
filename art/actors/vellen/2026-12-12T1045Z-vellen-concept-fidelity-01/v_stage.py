exec(open('common.py').read())
p='Retained pressure cage'
for o in list(s.objects):
 if o.name.startswith(('Amber pressure pane','Amber aperture divider','Thin bevel crown','Armored glazing surround','Folded orange cheek skin','Replaceable wear key','Orange panel captive bolt')):o.hide_render=True;o.hide_set(True)
 if o.name.startswith('Closed pressure vessel'):o.data.materials.clear();o.data.materials.append(steel)
# One tall dark central pane, exposed yellow safety cage and trapezoid chin.
v=visor(p,0,(1.48,1.01),-.012,.98,.64,.80,smoke,gold,black)
flat('Thick cast brow over pressure glazing',p,[(-.77,1.05,.91),(.77,1.05,.91),(.72,.85,1.14),(-.72,.85,1.14)],(0,.7,.7),.17,steel)
for x in [-.62,.62]:
 box('Upper impact shoe',p,(x,.68,1.14),(.39,.47,.25),black,.054)
 for y in [.53,.71,.87]:cyl('Cab top captive nut',p,(x,y,1.25),(x,y,1.29),.032,bare)
flat('Heavy lipped ivory chin',p,[(-.75,1.52,-.06),(.75,1.52,-.06),(.62,1.49,-.25),(-.62,1.49,-.25)],(0,1,0),.14,white,.035)
box('Black recessed maintenance grille',p,(0,1.57,-.19),(.44,.04,.09),black,.012)
for j in range(6):box('Separated amber chin segments',p,(-.16+j*.064,1.595,-.188),(.042,.012,.035),amber,.008)
# Twin lower thrust bell mouths and almost-square up-high service pods.
for hand,sign in [('L',-1),('R',1)]:
 cheek='Detach_'+hand+'_warning_cheek'; shoulder=hand+'_shoulder';elbow=hand+'_elbow'; bmod='Detach_'+hand+'_bell_module'; pitch=hand+'_nozzle_pitch'
 x=sign
 flat('Bolt-on deep slate side armour',cheek,[(x*1.72,-.74,.04),(x*1.73,-.57,.72),(x*1.68,.69,.66),(x*1.74,.95,.38),(x*1.74,.76,-.06)],(x,0,0),.17,steel,.04)
 flat('Facet-cut ivory warning cheek',cheek,[(x*1.69,1.013,.00),(x*1.64,1.09,.54),(x*1.30,1.22,.68),(x*1.05,1.29,.54),(x*1.02,1.36,.17),(x*1.29,1.26,-.13)],(x,.85,0),.13,white)
 for y0 in [.08,.29]:
  flat('Orange repair stripe',cheek,[(x*1.16,1.31,.13+y0),(x*1.58,1.13,.04+y0),(x*1.58,1.13,.11+y0),(x*1.16,1.31,.22+y0)],(x,.85,0),.012,orange,.006)
 for y0,z in [(-.61,.18),(-.45,.58),(.56,.57),(.73,.18)]:cyl('Cheek captive bolt',cheek,(x*1.734,y0,z),(x*1.78,y0,z),.049,bare,w=.004,verts=8)
 hose('External folded safety grab rail',cheek,[(x*1.57,-.62,.58),(x*1.76,-.59,.82),(x*1.74,.19,.84),(x*1.69,.35,.67)],gold,.041)
 lampbank(bmod,(x*1.45,-.36,1.06),.63,.51,amber)
 box('Raised lamp mounting pack',bmod,(x*1.42,-.73,.98),(.68,.67,.54),steel,.055)
 bell('Layered belly thruster',pitch,(x*.59,-.49,-.60),.49,steel,amber)
 box('Massive articulated shoulder cover',shoulder,(x*1.66,1.02,-.38),(.52,.72,.67),steel,.09,(.06,x*.17,-x*.37))
 flat('Upper arm ivory wear shield',shoulder,[(x*1.93,1.30,-.30),(x*1.96,.80,-.17),(x*1.71,.76,.03),(x*1.54,1.09,-.18),(x*1.63,1.27,-.36)],(x,.6,.5),.105,white)
 for y0 in [.87,1.14]:cyl('Shoulder rivet',shoulder,(x*1.97,y0,-.22),(x*2.003,y0,-.22),.040,bare)
 box('Armoured rectangular tool gauntlet',elbow,(x*1.83,1.66,-.59),(.52,.40,.43),black,.06,(0,x*.11,-x*.15))
 box('Protective gauntlet slab',elbow,(x*1.85,1.66,-.355),(.43,.31,.13),steel,.035)
 hose('Visible arm service harness',shoulder,[(x*1.74,.76,-.12),(x*1.95,1.0,-.22),(x*1.97,1.19,-.34)],gold,.038)
 for k in range(3):box('Shoulder slotted ventilation',shoulder,(x*1.99,.92+k*.10,-.44),(.065,.064,.17),black,.012)
for x,y,h in [(-.34,-.64,.69),(-.08,-.72,.46),(.31,-.84,.58)]:
 box('Raised rear antenna plate',p,(x,y,1.07),(.17,.22,.12),black,.025)
 cyl('Fine tall antenna',p,(x,y,1.11),(x,y,1.11+h),.032,black,.004,10)
 cyl('Antenna termination',p,(x,y,1.11+h),(x,y,1.17+h),.042,bare,.004,10)
# Extend the forework with detachable segmented utility body, not fixed pasted detail.
q='Detach_L_tool'
for x,y,z,w in [(-1.85,2.02,-.53,.45),(-1.91,2.26,-.53,.45),(-1.94,2.49,-.54,.36)]:
 box('Drill recoil sleeve',q,(x,y,z),(.64,.24,w),steel,.05)
for j in range(4):
 box('Outer amber cable lock',q,(-2.12,2.05+j*.12,-.525),(.074,.071,.093),gold,.012)
exec(open("detail.py").read())
p='Retained pressure cage'
for side in (-1,1):
 q='Detach_'+('L' if side<0 else 'R')+'_warning_cheek'
 panelbreak(q,side*1.23,-.05,.51,side)
 for j in range(3):
  box('Raised louver frame',q,(side*1.76,-.38+j*.19,.27),(.054,.082,.235),bare,.01)
 for j in range(3):
  box('Flanged roof panel',p,(side*(.55+j*.134),-.26,1.03),(.113,.43,.084),steel,.015)
   # Left and right become a layered rather than a single toy-scale arm.
 q=('L' if side<0 else 'R')+'_elbow'
 for j in range(3):
  box('Exposed joint stacking',q,(side*(1.69+.108*j),1.76,-.35),(.073,.17,.066),bare,.010)
 for k in range(3):
  box('Tool bay front socket lip','Detach_L_tool',(-2.12+k*.199,2.56,-.51),(.087,.108,.116),bare,.024)
canopy_reflections(p,1.425,.24,.48,mat('Smoked soft copper reflection',(.051,.028,.017),None,.44,.19))

finish('vellen',(-5.8,9,2.95),(0,11,1.42),(-10,1.0,1.1))
