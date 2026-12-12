def guard(p,n,xc,y,z,w=.32):
 for dx in [-w*.47,w*.47]:
  for dz in [-.19,.19]:
   cyl(n+' machined nut',p,(xc+dx,y,z+dz),(xc+dx,y+.035,z+dz),.037,bare,.003,6)
def panelbreak(p,xc,y,z,sx):
 box('Racked safety appliance',p,(xc,y,z),(.43,.31,.34),black,.037)
 for i in range(5):
  box('Inset side heat vane',p,(xc+(i-2)*.068,y+.165,z+.025),(.035,.025,.215),bare,.004)
 guard(p,'Cover plate',xc,y+.02,z)
def canopy_reflections(p,y,z,w,m1):
 # One narrow hard glazing highlight and actual equipment blocks beyond frame; no graphic or HUD bitmap.
 flat('Off-axis optical bevel sheen',p,[(-w,y,z),(-w+.055,y,z),(-w+.21,y-.30,z+.62),(-w+.178,y-.30,z+.62)],(0,1,.48),.008,m1,.002)
