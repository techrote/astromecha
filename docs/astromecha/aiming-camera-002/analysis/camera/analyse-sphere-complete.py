"""Reconstruct Mission002 bounded-stroke sphere scenario from a retained report.
Usage: python analyse-sphere-complete.py REPORT_DIR OUTPUT_JSON
Required named checkpoints are documented in ANALYSIS-TOOLS.md.
"""
from pathlib import Path
import argparse,json,hashlib,numpy as np
from scipy.spatial.transform import Rotation
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
ap=argparse.ArgumentParser();ap.add_argument('report_dir',type=Path);ap.add_argument('output_json',type=Path);args=ap.parse_args();F=args.report_dir;O=args.output_json;O.parent.mkdir(parents=True,exist_ok=True);d=json.loads((F/'run.json').read_text());cps={c['name']:c for c in d['checkpoints']};inputs=sorted([x for b in d['instrumented_batches'] for x in b['payload']['inputs']],key=lambda x:x['sequence']);allrows={}
for b in d['instrumented_batches']:
 for r in b['payload']['renders']:allrows[r['camera_experimental']['state_process_frame']]=r
allrows=sorted(allrows.values(),key=lambda r:r['camera_experimental']['state_engine_us'])
for x in inputs:
 if x['class']=='InputEventMouseButton' and x['button']==2: pass
motion=[];rmb=False
for x in inputs:
 if x['class']=='InputEventMouseButton' and x['button']==2:rmb=x['pressed']
 if x['class']=='InputEventMouseMotion' and rmb and x['input_armed'] and not x['menu']:motion.append(x)
def stamp(name):return cps[name]['instrumented']['camera_experimental']['state_engine_us']
def block(start,end):return [r for r in allrows if stamp(start)<=r['camera_experimental']['state_engine_us']<=stamp(end)]
def quat(r):return Rotation.from_quat(r['camera_quaternion'])
result={'schema':1,'source':d['source']['commit'],'report_artifact_url':json.loads((F/'retrieval-receipt.json').read_text()).get('url') if (F/'retrieval-receipt.json').exists() else None,'scope':'Complete actual Firefox ordinary-input trace. Bounded RMB strokes with verified releases and independent-aim return strokes; not one uninterrupted raw-relative drag. Separate state/input clocks retained.','run_json_sha256':hashlib.sha256((F/'run.json').read_bytes()).hexdigest(),'phases':{}}
plots=[]
for name,start,end,axis in [('vertical_first','sphere-start','vertical-360',0),('vertical_repeated','vertical-persist','vertical-repeated',0),('horizontal','vertical-repeated','horizontal-360',1)]:
 rows=block(start,end);q=Rotation.from_quat([r['camera_quaternion'] for r in rows]);dq=(q[:-1].inv()*q[1:]).as_rotvec();integral=np.sum(dq,axis=0);path=float(np.sum(np.linalg.norm(dq,axis=1)));events=[x for x in motion if stamp(start)<x['engine_us']<=stamp(end)];delivered=np.sum([x['relative'] for x in events],axis=0);angles=np.r_[0,np.cumsum(dq[:,axis])];forward=q.apply(np.tile([0,0,-1],(len(rows),1)));body=Rotation.from_quat([r['render_hull_quaternion'] for r in rows]);bodypath=float(np.sum((body[1:]*body[:-1].inv()).magnitude()));maxstep=float(np.max(np.linalg.norm(dq,axis=1)));errors=[]
 initial=Rotation.from_quat(cps[start]['instrumented']['camera_experimental']['orientation']);pred=initial;ei=0
 for r in rows:
  while ei<len(events) and events[ei]['engine_us']<=r['camera_experimental']['state_engine_us']:
   ev=events[ei];dx,dy=ev['relative'];pred=pred*Rotation.from_rotvec([0,-dx*.003,0])*Rotation.from_rotvec([dy*.003,0,0]);ei+=1
  errors.append((pred.inv()*quat(r)).magnitude())
 # A timestamp tie may place the admitted input after the current camera update;
 # audit residual excluding tied event stamps rather than claiming impossible precision.
 tied={x['engine_us'] for x in events};validerrors=[e for r,e in zip(rows,errors) if r['camera_experimental']['state_engine_us'] not in tied]
 result['phases'][name]={'render_samples':len(rows),'admitted_orbit_motion_events':len(events),'delivered_game_pixels':delivered.tolist(),'local_quaternion_integral_rad':integral.tolist(),'camera_path_rad':path,'camera_path_degrees':float(np.rad2deg(path)),'maximum_render_step_rad':maxstep,'world_forward_y_minmax':[float(np.min(forward[:,1])),float(np.max(forward[:,1]))],'hull_path_rad':bodypath,'predicted_actual_quaternion_residual_rad_max_excluding_stamp_ties':float(max(validerrors)),'timestamp_ties_excluded':len(errors)-len(validerrors),'unprojectable_samples':sum(not r['camera_experimental']['projected_ship_visible'] for r in rows),'cropped_envelope_samples':sum(not r['camera_experimental']['model_bounds']['within_viewport'] for r in rows),'blocked_samples':sum(r['camera_experimental']['blocked'] for r in rows)}
 if name.startswith('vertical'):plots.append((name,np.array([(r['camera_experimental']['state_engine_us']-stamp(start))*1e-6 for r in rows]),angles,forward[:,1]))
for name,start,end in [('released_persistence','vertical-360','vertical-persist'),('standalone_hull_roll','independent-camera-roll','physical-hull-roll')]:
 rows=block(start,end);q=Rotation.from_quat([r['camera_quaternion'] for r in rows]);body=Rotation.from_quat([r['render_hull_quaternion'] for r in rows]);result['phases'][name]={'duration_camera_clock_s':(rows[-1]['camera_experimental']['state_engine_us']-rows[0]['camera_experimental']['state_engine_us'])*1e-6,'camera_path_rad':float(np.sum((q[1:]*q[:-1].inv()).magnitude())),'camera_max_difference_from_start_rad':float(np.max((q[0].inv()*q).magnitude())),'hull_path_degrees':float(np.rad2deg(np.sum((body[1:]*body[:-1].inv()).magnitude())))}
# Isolate actual Q down/up while RMB is held; no surrounding orbit or aiming input.
qdown=next(x for x in inputs if x.get('physical_keycode')==81 and x.get('pressed'));qup=next(x for x in inputs if x.get('physical_keycode')==81 and not x.get('pressed') and x['engine_us']>qdown['engine_us']);rows=[r for r in allrows if qdown['engine_us']<=r['camera_experimental']['state_engine_us']<=qup['engine_us']];q=Rotation.from_quat([r['camera_quaternion'] for r in rows]);body=Rotation.from_quat([r['render_hull_quaternion'] for r in rows]);path=float(np.sum((q[1:]*q[:-1].inv()).magnitude()));forward=q.apply(np.tile([0,0,-1],(len(rows),1)));duration=(rows[-1]['camera_experimental']['state_engine_us']-rows[0]['camera_experimental']['state_engine_us'])*1e-6
result['phases']['independent_Q_camera_roll']={'render_samples':len(rows),'all_rendered_orbit_active':all(r['camera_experimental']['orbit_input_active'] for r in rows),'admitted_Q_hold_s':(qup['engine_us']-qdown['engine_us'])*1e-6,'covered_camera_duration_s':duration,'camera_path_degrees':float(np.rad2deg(path)),'mean_observed_rate_rad_s':path/duration,'hull_path_rad':float(np.sum((body[1:]*body[:-1].inv()).magnitude())),'maximum_forward_direction_change_rad':float(np.max(np.arccos(np.clip(np.sum(forward*forward[0],axis=1),-1,1))))}
fig,axes=plt.subplots(2,2,figsize=(12,7))
for col,(name,t,theta,y) in enumerate(plots):
 axes[0,col].plot(t,np.rad2deg(theta),color='#007a9b');axes[1,col].plot(t,y,color='#c16b25');axes[0,col].set_title(name.replace('_',' '));axes[0,col].set_ylabel('Accumulated local pitch (degrees)');axes[1,col].set_ylabel('Actual world forward Y');axes[1,col].set_xlabel('Camera-state time within phase (s)');axes[1,col].set_ylim(-1.08,1.08)
 for a in axes[:,col]:a.grid(alpha=.25)
fig.suptitle('Complete Firefox archive: repeated unrestricted vertical orbit\nActual admitted input and camera quaternions; hull attitude remains independent',fontsize=14);fig.text(.012,.012,'Pole crossings are demonstrated by signed accumulated local rotation and repeated forward-direction extremes, not final quaternion alone.',fontsize=9);fig.tight_layout(rect=(0,.04,1,.91));fig.savefig(O.with_suffix('.png'),dpi=165);plt.close(fig)
O.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
