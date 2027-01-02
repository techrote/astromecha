"""Compare first-R lateral acquisition in Mission002 regression reports.
Usage: python analyse-lateral-lock-comparison.py BEFORE_REPORT AFTER_REPORT OUTPUT_JSON
"""
import argparse,pathlib,json,hashlib,numpy as np
from scipy.spatial.transform import Rotation
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
ap=argparse.ArgumentParser();ap.add_argument('before_report',type=pathlib.Path);ap.add_argument('after_report',type=pathlib.Path);ap.add_argument('output_json',type=pathlib.Path);args=ap.parse_args();O=args.output_json;O.parent.mkdir(parents=True,exist_ok=True);cases={};result={'schema':1,'kind':'actual_ordinary_input_3D_to_axial_camera_acquisition_comparison','scope':'Camera-state timestamps and displacement relative to each contemporaneous nominal follow position; excludes intended3m height acquisition. Distinct actual input durations and video-clock uncertainty retained.','cases':{}}
for name,folder,color in [('uncorrected-regressions',args.before_report,'#b33136'),('corrected-regressions',args.after_report,'#006eaa')]:
 raw=folder/'run.json';d=json.loads(raw.read_text());label=('Before · ' if name.startswith('uncorrected') else 'After · ')+d['source']['commit'][:8];summary=json.loads((folder/'characterisation-summary.json').read_text());inputs=[x for b in d['instrumented_batches'] for x in b['payload']['inputs']];rkey=next(x for x in inputs if x.get('physical_keycode')==82 and x.get('pressed'));dkey=next(x for x in inputs if x.get('physical_keycode')==68 and x.get('pressed'));t0=rkey['engine_us'];unique={}
 for batch in d['instrumented_batches']:
  for row in batch['payload']['renders']:
   c=row.get('camera_experimental',{});stamp=c.get('state_engine_us',0)
   if t0-600000<=stamp<=t0+1500000:unique[c['state_process_frame']]=row
 rows=sorted(unique.values(),key=lambda r:r['camera_experimental']['state_engine_us']);t=[];e=[];height=[];speed=[];locks=[]
 for row in rows:
  c=row['camera_experimental'];q=Rotation.from_quat(row['camera_quaternion']);local=q.inv().apply(c['tether_displacement']);t.append((c['state_engine_us']-t0)*1e-6);e.append(local[:2]);height.append(q.inv().apply(np.array(c['nominal_position'])-np.array(row['render_hull_position']))[1]);speed.append(np.linalg.norm(c['target_velocity']));locks.append(c['lock_state'])
 t=np.array(t);e=np.array(e);height=np.array(height);speed=np.array(speed);dt=np.diff(t);steps=np.linalg.norm(np.diff(e,axis=0),axis=1);rates=steps/dt;first=next(i for i,r in enumerate(rows) if r['camera_experimental']['lock_requested']);before=first-1;locked=next(i for i,r in enumerate(rows) if r['camera_experimental']['lock_state']=='locked');on=np.where((t[1:]>=0)&(t[1:]<=.9))[0];metrics={'source':d['source']['commit'],'artifact':json.loads((folder/'retrieval-receipt.json').read_text()).get('url') if (folder/'retrieval-receipt.json').exists() else None,'run_json_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'R_input_engine_us':t0,'R_input_physics_tick':rkey['tick'],'D_before_R_actual_input_s':(t0-dkey['engine_us'])*1e-6,'render_observations':len(rows),'sample_interval_s':{'median':float(np.median(dt)),'min':float(min(dt)),'max':float(max(dt))},'last_prelock_lateral_offset_m':float(np.linalg.norm(e[before])),'first_postlock_lateral_offset_m':float(np.linalg.norm(e[first])),'first_observed_lateral_step_m':float(np.linalg.norm(e[first]-e[before])),'first_step_interval_s':float(t[first]-t[before]),'max_lateral_step_m_acquisition':float(max(steps[on])),'max_observed_lateral_step_rate_m_s_acquisition':float(max(rates[on])),'first_observed_lock_after_R_s':float(t[locked]),'body_speed_at_first_camera_update_m_s':float(speed[first]),'video_sync_uncertainty_s':summary['video_analysis']['sync']['conservative_observed_alignment_uncertainty_s'],'body_collision_receipts':summary['counts']['collisions']};result['cases'][name]=metrics;cases[name]={'t':t,'e':e,'height':height,'speed':speed,'rates':rates,'label':label,'color':color}
fig,axs=plt.subplots(4,1,figsize=(11,10),sharex=True)
for c in cases.values():
 axs[0].plot(c['t'],c['e'][:,0],'.-',label=c['label'],color=c['color'],markersize=3)
 axs[1].plot(c['t'][1:],c['rates'],'.-',color=c['color'],markersize=3)
 axs[2].plot(c['t'],c['height'],'.-',color=c['color'],markersize=3)
 axs[3].plot(c['t'],c['speed'],'.-',color=c['color'],markersize=3)
for ax in axs:ax.grid(alpha=.25);ax.axvline(0,color='black',linestyle=':',linewidth=1);ax.set_xlim(-.35,1.1)
axs[0].set_ylabel('Lateral tether offset (m)');axs[0].legend();axs[1].set_ylabel('Observed lateral\nstep / interval (m/s)');axs[2].set_ylabel('Intended height (m)');axs[3].set_ylabel('Physical craft speed (m/s)');axs[3].set_xlabel('Camera-state monotonic time relative to admitted Godot R input (s)')
fig.suptitle('Actual Firefox gameplay: preserving3D lag while acquiring axial lock\nFinite lateral transition replaces one-frame reset; vertical recentering remains explicit',fontsize=14)
fig.text(.01,.008,'Stress setting ω1rad/s, ζ1,3D follow; seed1701. Inputs are comparable, not identical-duration. No collisions. Video alignment is not frame accurate.',fontsize=8);fig.tight_layout(rect=(0,.035,1,.94));fig.savefig(O.with_suffix('.png'),dpi=165);plt.close(fig)
O.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
