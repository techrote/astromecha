"""Four actual browser tether runs, with delivered-input exposure and pose bounds."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

repo=Path(os.environ.get('ASTROMECHA_REPO','.'))
sys.path.insert(0,str(repo/'tools/astromecha/gameplay_lab'))
import highrate_analysis as h

TAGS=['rigid-clean','radial-soft-clean','elastic3d-clean','radial-repeat-clean']

def dot(a,b):return sum(x*y for x,y in zip(a,b))
def camera_metric(row):
    state=row['camera_experimental'];displacement=state['tether_displacement'];axis=[-x for x in row['camera_forward']]
    axial=dot(displacement,axis);lateral=[x-axial*y for x,y in zip(displacement,axis)]
    return {'magnitude_m':h.length(displacement),'axial_m':axial,'lateral_m':h.length(lateral)}

def settling(rows,release,threshold):
    if not rows:return {'qualified_settling':False,'reason':'No rendered coast observations'}
    values=[camera_metric(r)['magnitude_m'] for r in rows]
    bad=[i for i,x in enumerate(values) if x>threshold];index=bad[-1]+1 if bad else 0
    good=index<len(rows) and rows[-1]['simulation_s']-rows[index]['simulation_s']>=.5
    return {'threshold_m':threshold,'coast_render_samples':len(rows),
        'available_simulation_span_s':rows[-1]['simulation_s']-release['simulation_s'],
        'qualified_settling':good,'release_to_settle_simulation_s':rows[index]['simulation_s']-release['simulation_s'] if good else None,
        'release_to_settle_wall_s':(rows[index]['engine_us']-release['engine_us'])/1e6 if good else None,
        'end_displacement_m':values[-1],
        'criterion':'After actual W key release, remain <=max(1 cm,5% observed phase peak) through next actuator input for at least0.5 simulated seconds; includes real engine spool tail.'}

def evaluate(run,exposure,receipt):
    streams=h.extract(run);physics=streams['samples'];allrenders=streams['renders']
    first=next(s for s in physics if s['requested_throttle']>0);last=run['final_workload_state']['physics_tick']
    rendered=[s for s in allrenders if first['tick']<=s['tick']<=last and not s.get('paused')]
    physical=[s for s in physics if first['tick']<=s['tick']<=last]
    initial_center=rendered[0]['hull_projected'];initial_orientation=rendered[0]['camera_quaternion']
    states=[s['camera_experimental'] for s in rendered];metrics=[camera_metric(s) for s in rendered]
    visible=[s for s in rendered if s['hull_projected'] is not None]
    envelopes=[s['model_bounds'] for s in states if s.get('model_bounds')]
    framing=[h.length(h.subtract(s['hull_projected'],initial_center)) for s in visible]
    phases=[]
    for event in exposure['intervals']:
        if event['keycode']!=87:continue
        start,end,next_down=event['down'],event['up'],event['next_actuator_input']
        rows=[r for r in rendered if r['engine_us']>=start['engine_us'] and (not next_down or r['engine_us']<next_down['engine_us'])]
        coast=[r for r in rows if r['engine_us']>=end['engine_us']]
        release=next((s for s in physics if s['latest_input_sequence']>=end['sequence']),None)
        peak=max((camera_metric(r)['magnitude_m'] for r in rows),default=0)
        phases.append({'label':event['label'],'peak_displacement_m_through_release_tail':peak,
            'actual_exposure':event,'coast_settling':settling(coast,release,max(.01,peak*.05)) if release else None})
    result={'schema':1,'source':run['source'],'laboratory_commit':run['environment']['laboratory_commit'],
        'scenario':run['scenario'],'report_artifact':receipt,'observation_begin_tick':first['tick'],'observation_end_tick':last,
        'first_actual_main_command_simulation_s':first['simulation_s'],
        'settings':{k:run['final_workload_state']['settings'][k] for k in ['camera_follow','camera_distance','camera_omega','camera_damping','camera_max_displacement']},
        'effective_follow_models':sorted(set(x['effective_follow_model'] for x in states)),
        'render_samples':len(rendered),'physics_samples':len(physical),'collision_signals':len(streams['collisions']),
        'actual_tether_displacement_m':h.stats(x['magnitude_m'] for x in metrics),
        'signed_axial_extension_m':h.stats(x['axial_m'] for x in metrics),
        'lateral_tether_displacement_m':h.stats(x['lateral_m'] for x in metrics),
        'spring_relative_velocity_m_s':h.stats(h.length(x['spring_relative_velocity']) for x in states),
        'camera_hull_separation_m':h.stats(x['separation'] for x in states),
        'camera_orientation_change_from_first_deg':h.stats(math.degrees(h.length(h.quaternion_velocity(initial_orientation,s['camera_quaternion'],1))) for s in rendered),
        'initial_hull_projected_px':initial_center,'framing_change_from_initial_px':h.stats(framing),
        'framing_change_from_initial_fraction_height':h.stats(x/rendered[0]['viewport'][1] for x in framing),
        'model_envelope_height_px':h.stats(e['screen_max'][1]-e['screen_min'][1] for e in envelopes),
        'model_envelope_width_px':h.stats(e['screen_max'][0]-e['screen_min'][0] for e in envelopes),
        'model_envelope_near_clearance_m':h.stats(e['near_plane_clearance_m'] for e in envelopes),
        'model_envelope_min_visible_fraction':min((e['visible_envelope_fraction'] for e in envelopes),default=None),
        'model_envelope_crop_frames':sum(not e['within_viewport'] for e in envelopes),
        'ship_unprojectable_frames':sum(s['hull_projected'] is None for s in rendered),
        'obstruction_frames':sum(s['blocked'] for s in states),'actual_path_blocked_frames':sum(s['path_blocked'] for s in states),
        'clearance_failed_frames':sum(s['clearance_failed'] for s in states),'burn_and_coast_phases':phases,
        'all_actuator_exposure':exposure['intervals'],
        'limits':['These are actual ordinary-input runs with unequal actuator exposure, not identical trajectories or randomized treatment replicates.',
            'Camera rows use actual postdraw observations and observer integrated simulation clock; physics rows are a separate post-command phase.',
            'Positive axial displacement means camera behind nominal along camera-back; lateral means perpendicular to that axis.',
            'Framing is movement from each run initial ship projection; the nominal vertical offset intentionally places the craft below the viewport centre.',
            'Model bounds are conservative mesh/tool-sweep AABBs, not visible silhouette; exclude exhaust. Full bounds visibility does not establish human legibility.',
            'No collision or obstruction occurred in these clean profiles; the separate obstruction campaign contains adverse clipping/framing evidence.',
            'Settling includes finite actuator spool response and limited quiet windows; it is not a pure spring step-response estimate or comfort measurement.']}
    return result,rendered,physical

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('campaign',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(5,1,figsize=(13,13.5),sharex=True)
    colors=['#555555','#0077bb','#cc3311','#009988'];results=[]
    for tag,color in zip(TAGS,colors):
        report=args.campaign/f'ASTROMECHA-camera002-{tag}-firefox-reports';run=json.loads((report/'run.json').read_text());exposure=json.loads((report/'actuator-exposure-review.json').read_text());receipt=json.loads((report/'retrieval-receipt.json').read_text())
        result,r,p=evaluate(run,exposure,receipt);results.append({'tag':tag,**result});origin=result['first_actual_main_command_simulation_s']
        pt=[x['simulation_s']-origin for x in p];rt=[x['simulation_s']-origin for x in r];rm=[camera_metric(x) for x in r]
        axes[0].plot(pt,[56*x['main_output'] for x in p],color=color,label=tag,linewidth=1)
        axes[1].plot(pt,[h.length(x['velocity']) for x in p],color=color,linewidth=1)
        axes[2].plot(rt,[x['axial_m'] for x in rm],color=color,linewidth=1.2)
        axes[3].plot(rt,[x['lateral_m'] for x in rm],color=color,linewidth=1.2)
        axes[4].plot(rt,[h.length(h.subtract(x['hull_projected'],result['initial_hull_projected_px'])) if x['hull_projected'] else math.nan for x in r],color=color,linewidth=1.2)
    for axis,label in zip(axes,['Main delivered force (kN)','Craft speed (m/s)','Camera axial offset (m)','Camera lateral offset (m)','Ship framing shift (logical px)']):
        axis.set_ylabel(label);axis.grid(alpha=.25)
    axes[0].legend(ncol=4,loc='upper right',fontsize=8);axes[-1].set_xlabel('Actual integrated simulation time since first observed main-thrust command (s)')
    fig.suptitle('Actual clean camera runs: rigid, radial, 3D and radial repeat\nApplication 7d584370 / laboratory d22c17a7 — actual actuator inputs differ',fontsize=13)
    fig.text(.01,.01,'Frame/physics phases remain separate. Camera attitude change is zero in every archived clean-run frame. AABB visibility is a conservative framing proxy.',fontsize=9)
    fig.tight_layout(rect=[0,.03,1,.95]);fig.savefig(args.output/'clean-camera-comparison.png',dpi=160);plt.close(fig)
    native_path=repo/'docs/astromecha/aiming-camera-002/camera-rapier-geometry.json';native=json.loads(native_path.read_text())
    document={'schema':1,'cases':results,'native_prescribed_pose_reference':{'path':str(native_path.relative_to(repo)),
        'sha256':hashlib.sha256(native_path.read_bytes()).hexdigest(),'source_commit':native['source_commit'],
        'source_hashes':native['source_hashes'],'engine':native['engine'],'backend':native['backend'],
        'checks':len(native['checks']),'failures':native['failures'],'qualification_boundary':native['qualification_boundary'],
        'selected_checks':[x for x in native['checks'] if any(w in x['check'] for w in ['vertical revolutions','continuous','fixture hull','tumbling basis','directly astern','release preserves','roll has','rate invariance'])]},
        'interpretation':'Use measured actuator profiles and displacement together. Native prescribed geometry and analytical kernel tests remain separate from ordinary browser gameplay and subjective owner evaluation.'}
    (args.output/'clean-camera-comparison.json').write_text(json.dumps(document,indent=2)+'\n')
    print(json.dumps([{'tag':r['tag'],'peak_m':r['actual_tether_displacement_m']['max'],'axial':r['signed_axial_extension_m'],'lateral_max_m':r['lateral_tether_displacement_m']['max'],'framing_max_px':r['framing_change_from_initial_px']['max'],'camera_angle_max_deg':r['camera_orientation_change_from_first_deg']['max'],'crops':r['model_envelope_crop_frames'],'coast_settling':[x['coast_settling'] for x in r['burn_and_coast_phases']]} for r in results],indent=2))

if __name__=='__main__':main()
