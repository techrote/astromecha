import struct,json,math
import numpy as np
fn='bramble.glb';b=open(fn,'rb').read();L=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+L]);data=b[28+L:]
def accessor(k,dim):
 a=j['accessors'][k];v=j['bufferViews'][a['bufferView']]; assert a['componentType']==5126
 return np.frombuffer(data,offset=v.get('byteOffset',0)+a.get('byteOffset',0),dtype='<f4',count=a['count']*dim).reshape(-1,dim).astype(float)
q=next(q for q in j['animations'] if q['name']=='operate_Drill_spin')
c=next(c for c in q['channels'] if c['target']['path']=='rotation' and j['nodes'][c['target']['node']]['name']=='Drill_spin')
S=q['samplers'][c['sampler']]
t=accessor(S['input'],1)[:,0];a=accessor(S['output'],4)
a/=np.linalg.norm(a,axis=1,keepdims=True)
deg=lambda d:math.degrees(2*math.acos(np.clip(abs(d),0,1)))
e=deg(a[0]@a[-1]);speeds=[deg(u@v)/dt for u,v,dt in zip(a[:-1],a[1:],np.diff(t))]
r={'target':j['nodes'][c['target']['node']]['name'],'interpolation':S.get('interpolation','LINEAR'),'length_s':float(t[-1]-t[0]),'keys':len(t),'endpoint_angle_jump_deg':e,'first_step_deg_s':speeds[0],'last_step_deg_s':speeds[-1],'steps_deg_s_min':min(speeds),'steps_deg_s_max':max(speeds),'same_pose_including_sign':bool(e<1e-4)}
open('seam.json','w').write(json.dumps(r,indent=2)+'\n');print(r)
