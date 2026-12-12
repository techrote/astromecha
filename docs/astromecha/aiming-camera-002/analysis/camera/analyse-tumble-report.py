"""Analyze one source-matched browser tumble report with actual clock separation.
Usage: python analyse-tumble-report.py REPORT_DIR OUTPUT_JSON
Retains observed monotonic rates and separately uses actual camera integrator deltas
only when successive controller process-frame identities are consecutive.
"""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt

def clean(v):
 if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
 if isinstance(v,list):return [clean(x) for x in v]
 if isinstance(v,(float,np.floating)) and not np.isfinite(v):return None
 return v

def stats(a):
 a=np.asarray(a,dtype=float);a=a[np.isfinite(a)]
 return {'n':len(a),'min':float(np.min(a)),'median':float(np.median(a)),'p95':float(np.quantile(a,.95)),'max':float(np.max(a))} if len(a) else {'n':0}

def analyse(folder):
 raw=folder/'run.json';d=json.loads(raw.read_text());inputs=[x for b in d['instrumented_batches'] for x in b['payload']['inputs']];Rkey=next(x for x in inputs if x.get('physical_keycode')==82 and x.get('pressed'));t0=Rkey['engine_us'];states={}
 for b in d['instrumented_batches']:
  for r in b['payload']['renders']:
   c=r['camera_experimental'];stamp=c['state_engine_us']
   if t0-1000000<=stamp<=t0+14000000:states[c['state_process_frame']]=r
 r=sorted(states.values(),key=lambda x:x['camera_experimental']['state_engine_us']);c=[x['camera_experimental'] for x in r];time=np.array([(x['state_engine_us']-t0)*1e-6 for x in c]);frame=np.array([x['state_process_frame'] for x in c]);quat=Rotation.from_quat([x['camera_quaternion'] for x in r]);turn=(quat[1:]*quat[:-1].inv()).as_rotvec();wall_dt=np.diff(time);wall_rate=turn/wall_dt[:,None];wall_acc=np.diff(wall_rate,axis=0)/((wall_dt[1:]+wall_dt[:-1])*.5)[:,None];locked=np.array([x['lock_state']=='locked' for x in c]);firstlock=next((i for i,x in enumerate(c) if x['lock_requested'] and x['lock_state']=='locked' and time[i]>=0),None)
 acquisition=(time[1:]>=0)&(~locked[1:]);withhandoff=(time[1:]>=0)&(time[1:]<=(time[firstlock]+.15 if firstlock is not None else 14))
 accelmask=withhandoff[1:]&withhandoff[:-1];wallnorm=np.linalg.norm(wall_acc,axis=1);peak=np.where(accelmask)[0][np.argmax(wallnorm[accelmask])]
 pairs=[x for b in d['instrumented_batches'] for x in b['payload']['clock_pairs']];offset=float(np.median([x['browser_ms']/1000-(x['engine_before_us']+x['engine_after_us'])/2e6 for x in pairs]));sync=json.loads((folder/'sync-validation.json').read_text());video=lambda t:t0*1e-6+t+offset-sync['browser_s_minus_video_s']
 physics=[x for b in d['instrumented_batches'] for x in b['payload']['samples']];pr=next((x for x in physics if x['engine_us']>=t0),{})
 result={'schema':1,'source':d['source'],'report_artifact':json.loads((folder/'retrieval-receipt.json').read_text()) if (folder/'retrieval-receipt.json').exists() else None,'run_json_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'R_input':Rkey,'hull_angular_speed_near_R_rad_s':float(np.linalg.norm(pr.get('angular_velocity',[np.nan]*3))),'first_observed_exact_lock_after_R_s':float(time[firstlock]) if firstlock is not None else None,'camera_samples':len(r),'camera_wall_interval_s':stats(wall_dt),'observed_acquisition_camera_rate_rad_s':stats(np.linalg.norm(wall_rate[acquisition],axis=1)),'observed_acquisition_and_handoff_vector_acceleration_rad_s2':stats(wallnorm[accelmask]),'largest_vector_acceleration_event':{'after_R_s':float(time[peak+2]),'video_s':video(time[peak+2]),'rates_world_rad_s':[wall_rate[peak].tolist(),wall_rate[peak+1].tolist()],'wall_intervals_s':wall_dt[peak:peak+2].tolist()},'video_alignment_uncertainty_s':sync['conservative_observed_alignment_uncertainty_s'],'locked_cached_error_rad':stats([x['lock_angle_error_rad'] for x in c if x['lock_state']=='locked']),'limits':['Observed wall-clock angular derivatives are sampled presentation proxies, not exact integrator commands.','Exact lock must be compared with matching cached/interpolated hull state, not a different physics callback.','No human comfort claim.']}
 raw_step=np.array([x.get('step_delta_s',np.nan) for x in c]);step=np.minimum(raw_step,0.25);complete=np.array([x.get('angular_acquisition_complete',False) for x in c]);valid=np.isfinite(step[1:])&(step[1:]>0)&(np.diff(frame)==1);integrator_rate=np.full_like(turn,np.nan);integrator_rate[valid]=turn[valid]/step[1:][valid,None];integrator_acc=np.full((max(len(turn)-1,0),3),np.nan);av=valid[1:]&valid[:-1];integrator_acc[av]=np.diff(integrator_rate,axis=0)[av]/((step[2:]+step[1:-1])*.5)[av,None]
 turning=withhandoff[1:]&withhandoff[:-1]&(np.linalg.norm(wall_rate[1:],axis=1)>.25)&(np.linalg.norm(wall_rate[:-1],axis=1)>.25)
 result['large_rate_direction_reversals_during_acquisition_and_handoff']=int(np.sum((np.sum(wall_rate[1:]*wall_rate[:-1],axis=1)<0)&turning))
 all_locked=[x for b in d['instrumented_batches'] for x in b['payload']['renders'] if x['camera_experimental']['lock_state']=='locked']
 if all_locked:
  hq=Rotation.from_quat([x['render_hull_quaternion'] for x in all_locked]);cq=Rotation.from_quat([x['camera_quaternion'] for x in all_locked]);local=hq.inv().apply(np.array([x['camera_experimental']['actual_position'] for x in all_locked])-np.array([x['render_hull_position'] for x in all_locked]))
  result['all_locked_render_geometry']={'samples':len(all_locked),'quaternion_error_degrees':stats(np.rad2deg((hq.inv()*cq).magnitude())),'off_axis_m':stats(np.linalg.norm(local[:,:2],axis=1)),'astern_distance_m':stats(local[:,2]),'blocked_samples':sum(x['camera_experimental']['blocked'] for x in all_locked),'unprojectable_samples':sum(not x['camera_experimental']['projected_ship_visible'] for x in all_locked)}
 result['camera_raw_step_delta_s']=stats(raw_step);result['acquisition_clamped_delta_samples']=int(np.sum((raw_step>0.25)&(time>=0)&(~complete)));result['camera_integrator_delta_s']=stats(step);result['consecutive_process_state_pairs']=int(sum(valid));result['integrator_time_rate_rad_s']=stats(np.linalg.norm(integrator_rate[withhandoff],axis=1));result['integrator_time_vector_acceleration_rad_s2']=stats(np.linalg.norm(integrator_acc[accelmask],axis=1));result['explicit_acquisition_rate_rad_s']=stats([np.linalg.norm(x.get('acquisition_angular_velocity',[np.nan]*3)) for i,x in enumerate(c) if time[i]>=0 and not complete[i]]);result['explicit_acquisition_acceleration_rad_s2']=stats([np.linalg.norm(x.get('acquisition_acceleration',[np.nan]*3)) for i,x in enumerate(c) if time[i]>=0 and not complete[i]])
 if firstlock is not None and firstlock>=2:
  i=firstlock;result['handoff']={'cached_error_rad':c[i]['lock_angle_error_rad'],'integrator_mean_angular_rate_rad_s':integrator_rate[i-1].tolist(),'integrator_sample_vector_acceleration_rad_s2':float(np.linalg.norm(integrator_acc[i-2])),'observed_wall_vector_acceleration_rad_s2':float(np.linalg.norm(wall_acc[i-2])),'state_frame':int(frame[i])}
 return clean(result),{'t':time,'wall_rate':wall_rate,'wall_acc':wall_acc,'integrator_rate':integrator_rate,'integrator_acc':integrator_acc,'error':[x['lock_angle_error_rad'] for x in c],'step':step,'wall_dt':wall_dt}

def plot(result,a,path):
 fig,ax=plt.subplots(4,1,figsize=(11,10),sharex=True);t=a['t'];ax[0].plot(t[1:],a['wall_rate'][:,2],label='Wall-clock observed world-Z',color='#b13c45');ax[0].plot(t[1:],a['integrator_rate'][:,2],label='Integrator-time world-Z',color='#00769b');ax[0].legend();ax[0].set_ylabel('Signed camera roll\nrate (rad/s)');ax[1].plot(t[2:],np.linalg.norm(a['wall_acc'],axis=1),color='#b13c45',label='Wall-clock observed proxy');ax[1].plot(t[2:],np.linalg.norm(a['integrator_acc'],axis=1),color='#00769b',label='Integrator-time');ax[1].set_ylabel('Vector angular\nacceleration (rad/s²)');ax[1].legend();ax[2].plot(t,np.rad2deg(a['error']),color='#006f9c');ax[2].set_ylabel('Cached camera-to-hull\nquaternion error (degrees)');ax[3].plot(t[1:],a['wall_dt']*1000,label='Observed wall interval',color='#666666');ax[3].plot(t,a['step']*1000,label='Camera step delta',color='#00769b');ax[3].set_ylabel('Timing (ms)');ax[3].legend();ax[3].set_xlabel('Camera-state monotonic time relative to admitted R (s)')
 for z in ax:z.grid(alpha=.25);z.set_xlim(-.3,12.5)
 fig.suptitle('Actual browser tumble acquisition — '+result['source']['commit'][:8]+'\nIntegrator and observed presentation clocks remain separate',fontsize=14);fig.tight_layout(rect=(0,0,1,.94));fig.savefig(path,dpi=165);plt.close(fig)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('report_dir',type=Path);p.add_argument('output_json',type=Path);args=p.parse_args();r,a=analyse(args.report_dir);args.output_json.write_text(json.dumps(r,indent=2)+'\n');plot(r,a,args.output_json.with_suffix('.png'));print(json.dumps({k:v for k,v in r.items() if k not in ['report_artifact','R_input']},indent=2))
