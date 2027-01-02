"""Actual ordinary-input actuator exposure; no nominal-duration substitution."""
import bisect
import json
import math
import os
import sys
from pathlib import Path

repo=Path(os.environ.get('ASTROMECHA_REPO','.'))
sys.path.insert(0,str(repo/'tools/astromecha/gameplay_lab'))
import highrate_analysis as h

KEYS={87:'W_main',66:'B_brake',65:'A_lateral',68:'D_lateral',32:'Space_vertical',86:'V_vertical'}

def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]

def rotate(q,v):
    q=[x/h.length(q) for x in q];u=q[:3];t=[2*x for x in cross(u,v)];uv=cross(u,t)
    return [v[i]+q[3]*t[i]+uv[i] for i in range(3)]

def phase(samples,main_capacity):
    if not samples:return None
    first,last=samples[0],samples[-1]
    local=[0.,0.,0.];world=[0.,0.,0.];main_impulse=0.;rcs=[0.,0.,0.]
    for s in samples:
        dt=s['physics_delta_s'];force=s['delivered_force'];wf=rotate(s['hull_quaternion'],force)
        main=(main_capacity*s['main_output']) if main_capacity is not None else None
        for i in range(3):
            local[i]+=force[i]*dt;world[i]+=wf[i]*dt
            if main is not None:rcs[i]+=(force[i]+(main if i==2 else 0))*dt
        if main is not None:main_impulse+=main*dt
    return {'first_tick':first['tick'],'last_tick':last['tick'],'physics_samples':len(samples),
        'simulation_step_sum_s':sum(s['physics_delta_s'] for s in samples),
        'simulation_clock_span_s':last['simulation_s']-first['simulation_s'],
        'engine_wall_span_s':(last['engine_us']-first['engine_us'])/1e6,
        'requested_main_thrust_ticks':sum(s['requested_throttle']>0 for s in samples),
        'brake_command_ticks':sum(s['brake'] for s in samples),
        'main_output_fraction':h.stats(s['main_output'] for s in samples),
        'main_output_time_integral_s':sum(s['main_output']*s['physics_delta_s'] for s in samples),
        'delivered_force_magnitude_n':h.stats(h.length(s['delivered_force']) for s in samples),
        'delivered_local_force_integral_ns':local,
        'derived_world_force_integral_ns':world,
        'derived_main_force_integral_magnitude_ns':main_impulse if main_capacity is not None else None,
        'derived_local_rcs_force_integral_ns':rcs if main_capacity is not None else None,
        'requested_rcs_force_integral_ns':[sum(s['requested_rcs_force'][i]*s['physics_delta_s'] for s in samples) for i in range(3)],
        'command_admission_tick_mismatch_samples':sum(s['tick']!=s['command_admission_tick'] for s in samples),
        'initial_position_m':first['position'],'final_position_m':last['position'],
        'initial_velocity_m_s':first['velocity'],'final_velocity_m_s':last['velocity'],
        'peak_speed_m_s':max(h.length(s['velocity']) for s in samples),
        'hull_orientation_change_from_first_deg':h.stats(math.degrees(h.length(h.quaternion_velocity(first['hull_quaternion'],s['hull_quaternion'],1))) for s in samples)}

def evaluate(run):
    streams=h.extract(run);samples=streams['samples'];inputs=streams['inputs']
    # Source: handling_profiles.gd industrial main_force_n; thruster_system.gd
    # reports main_output as the interval mean of two identical aligned engines.
    main_capacity=56000. if (run.get('initial_state') or {}).get('profile')=='industrial' else None
    pending={};pairs=[];counts={}
    for e in inputs:
        key=e.get('physical_keycode')
        if e.get('class')!='InputEventKey' or key not in KEYS or e.get('echo'):continue
        if e.get('pressed'):
            pending[key]=e
        elif key in pending:
            start=pending.pop(key);counts[key]=counts.get(key,0)+1
            pairs.append({'label':f'{KEYS[key]}_{counts[key]}','keycode':key,'down':start,'up':e})
    pairs.sort(key=lambda x:x['down']['sequence'])
    result=[]
    for i,pair in enumerate(pairs):
        a,b=pair['down'],pair['up']
        held=[s for s in samples if a['sequence']<=s['latest_input_sequence']<b['sequence']]
        next_down=pairs[i+1]['down'] if i+1<len(pairs) else None
        extended=[s for s in samples if a['sequence']<=s['latest_input_sequence'] and (not next_down or s['latest_input_sequence']<next_down['sequence'])]
        result.append({**pair,'actual_engine_key_hold_s':(b['engine_us']-a['engine_us'])/1e6,
            'engine_tick_counter_difference':b['tick']-a['tick'],
            'held_command_phase':phase(held,main_capacity),
            'through_release_tail_until_next_actuator_input':phase(extended,main_capacity) if pair['keycode']==87 else None,
            'next_actuator_input':next_down})
    return {'schema':1,'source':run.get('source'),'laboratory_commit':(run.get('environment') or {}).get('laboratory_commit'),
        'scenario':run.get('scenario'),'status':run.get('status'),'collision_signals':len(streams['collisions']),
        'main_capacity_n_from_industrial_source':main_capacity,'intervals':result,
        'limits':['Physics observations are post-command, and delivered force is the last actuator interval mean. Local force integrals sum force*physics_delta_s; the observed velocity belongs to its own solver phase.',
            'Input exposure uses actual engine key-event sequences and observed command samples, not requested pilot tick durations.',
            'World force integral rotates each local vector by its observed physical hull quaternion; it is derived from snapshots, not a per-solver-impulse receipt.',
            'Main/RCS split uses the unchanged industrial two-engine 56000 N source capacity and reported main interval-mean output. It would require reconsideration for damaged/different engine layouts.',
            'A W release does not instantly remove engine spool output. The extended phase explicitly includes the release tail/coasting until the next ordinary actuator input.',
            'No force is inferred from camera tether motion; camera physics and spacecraft actuator exposure remain separate.']}

if __name__=='__main__':
    path=Path(sys.argv[1]);result=evaluate(json.loads((path/'run.json').read_text()))
    (path/'actuator-exposure-review.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'scenario':result['scenario'],'intervals':[{'label':x['label'],'held_wall_s':x['actual_engine_key_hold_s'],
        'ticks':x['held_command_phase']['physics_samples'],'step_sum_s':x['held_command_phase']['simulation_step_sum_s'],
        'force_integral_ns':x['held_command_phase']['delivered_local_force_integral_ns'],
        'main_with_tail_ns':(x['through_release_tail_until_next_actuator_input'] or {}).get('derived_main_force_integral_magnitude_ns')} for x in result['intervals']]},indent=2))
