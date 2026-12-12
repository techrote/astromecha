"""Independent read-only analysis of executed alignment episode traces."""
import argparse
import bisect
import json
import math
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(os.environ.get("ASTROMECHA_REPO", ".")) / "tools/astromecha/gameplay_lab"))
import highrate_analysis as h


def cross(a, b):
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]


def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


def normalized(v):
    length=h.length(v)
    return [x/length for x in v] if length>1e-10 else None


def forward(q):
    x,y,z,w=[x/h.length(q) for x in q]
    return [-2*(x*z+w*y), -2*(y*z-w*x), -(1-2*(x*x+y*y))]


def evaluate(run):
    streams=h.extract(run)
    physics=streams['samples']
    episode_rows=[]
    current=[]
    groups=[]
    for sample in physics:
        active=(sample.get('alignment') or {}).get('active',False)
        if active and (not current or current[-1]['generation']==sample['generation']):
            current.append(sample)
        else:
            if current:
                groups.append(current)
            current=[sample] if active else []
    if current:
        groups.append(current)
    for group in groups:
        first,last=group[0],group[-1]
        errors=[math.degrees(s['alignment']['error_rad']) for s in group]
        axis=normalized(cross(forward(first['hull_quaternion']),first['alignment']['requested_direction']))
        signed=[]
        if axis:
            for sample in group:
                f=forward(sample['hull_quaternion']);target=sample['alignment']['requested_direction']
                signed.append(math.degrees(math.atan2(dot(cross(f,target),axis),dot(f,target))))
        settle={}
        for threshold in (1.0,0.1):
            valid=[i for i,error in enumerate(errors) if error<threshold]
            first_below=valid[0] if valid else None
            last_above=max((i for i,error in enumerate(errors) if error>=threshold),default=-1)
            settling_index=last_above+1
            settled=settling_index<len(group) and last['simulation_s']-group[settling_index]['simulation_s']>=1
            settle[str(threshold)]={
                'first_below_simulation_s':group[first_below]['simulation_s']-first['simulation_s'] if first_below is not None else None,
                'first_below_wall_s':(group[first_below]['engine_us']-first['engine_us'])/1e6 if first_below is not None else None,
                'remain_below_through_episode_end_at_least_one_second':settled,
                'settling_simulation_s':group[settling_index]['simulation_s']-first['simulation_s'] if settled else None,
                'settling_wall_s':(group[settling_index]['engine_us']-first['engine_us'])/1e6 if settled else None}
        target_first=first['alignment']['target_world']
        episode_rows.append({'start_tick':first['tick'],'end_tick':last['tick'],'physics_samples':len(group),
            'duration_simulation_s':last['simulation_s']-first['simulation_s'],
            'duration_wall_s':(last['engine_us']-first['engine_us'])/1e6,
            'modes':sorted(set(s['mode'] for s in group)),
            'activation_policies':sorted(set(s['alignment']['activation_policy'] for s in group)),
            'target_retained_samples':sum(s['alignment'].get('target_retained',False) for s in group),
            'camera_lock_requested_samples':sum((s.get('camera_experimental') or {}).get('lock_requested',False) for s in group),
            'initial_error_deg':errors[0],'final_error_deg':errors[-1],'absolute_error_deg':h.stats(errors),
            'signed_error_about_initial_target_plane_deg':h.stats(signed),
            'initial_plane_overshoot_deg':max(0,-min(signed)) if signed else None,
            'world_target_motion_from_initial_m':h.stats(h.length(h.subtract(s['alignment']['target_world'],target_first)) for s in group),
            'requested_rotation_magnitude':h.stats(h.length(s['requested_rotation']) for s in group),
            'hull_angular_speed_rad_s':h.stats(h.length(s['angular_velocity']) for s in group),
            'delivered_torque_magnitude_nm':h.stats(h.length(s['delivered_torque']) for s in group),
            'settling_thresholds_deg':settle})
    sample_times=[s['engine_us'] for s in physics]
    events=[]
    for event in streams['inputs']:
        if event.get('class')!='InputEventKey' or event.get('physical_keycode')!=70:
            continue
        i=bisect.bisect_left(sample_times,event['engine_us'])
        before=physics[i-1] if i else None
        after=physics[i] if i<len(physics) else None
        events.append({'input':event,'before_alignment':before.get('alignment') if before else None,
            'after_alignment':after.get('alignment') if after else None,
            'next_observed_physics_tick':after['tick'] if after else None,
            'input_to_next_observed_physics_ms':(after['engine_us']-event['engine_us'])/1000 if after else None})
    checkpoints=[]
    for checkpoint in run.get('checkpoints',[]):
        state=checkpoint.get('state') or checkpoint.get('instrumented') or {}
        physics_context=checkpoint.get('instrumented') or {}
        if not state.get('alignment'):
            continue
        checkpoints.append({'name':checkpoint['name'],'tick':state.get('tick',state.get('physics_tick')),
            'observation_source':'low_frequency_state' if checkpoint.get('state') else 'latest_physics_sample',
            'latest_physics_sample_tick':physics_context.get('tick'),
            'latest_physics_alignment_active':(physics_context.get('alignment') or {}).get('active'),
            'alignment':state['alignment'],'mode':state.get('mode'),
            'armed':state.get('armed'),'menu':state.get('menu'),'paused':state.get('paused'),
            'requested_rotation':state.get('requested_rotation'),
            'camera_freelook':state.get('camera_freelook'),
            'camera_lock_state':(state.get('camera_experimental') or state.get('camera') or {}).get('lock_state')})
    return {'schema':1,'source':run.get('source'),'scenario':run.get('scenario'),'script_status':run.get('status'),
        'episodes':episode_rows,'f_events':events,'checkpoints':checkpoints,
        'limitations':['Input-to-next-physics includes scene callback ordering and timer quantization; an event state change is not physical acquisition.',
            'Signed overshoot is projected onto the initial forward/target plane, not a general 3D attitude decomposition; omitted at a degenerate axis.',
            'Settling is retrospectively remaining below threshold through the recorded active episode for at least one simulation second, not a guarantee about unrecorded continuation.',
            'A moving world target or manual intervention can invalidate comparison of episode settling; world-target displacement and activation policy are retained.',
            'Episode lengths use physics simulation time and engine wall time separately.']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('reports',type=Path);args=p.parse_args()
    report=evaluate(json.loads((args.reports/'run.json').read_text()))
    (args.reports/'alignment-episode-review.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'scenario':report['scenario'],'episodes':report['episodes'],'f_events':len(report['f_events'])},indent=2))
