"""Read-only control state, mouse invariants and pause-aware endpoint review."""
import bisect
import json
import math
import os
import sys
from pathlib import Path

repo=Path(os.environ.get('ASTROMECHA_REPO','.'))
sys.path.insert(0,str(repo/'tools/astromecha/gameplay_lab'))
import highrate_analysis as h


def angle(a,b):
    value=h.quaternion_velocity(a,b,1)
    return math.degrees(h.length(value)) if value is not None else None


def compact(state):
    return {key:state.get(key) for key in ['tick','physics_tick','engine_us','process_frame','paused','menu','armed','mouse_captured','mode','alignment','requested_rotation'] if key in state}


def evaluate(run):
    streams=h.extract(run);physics=streams['samples'];renders=streams['renders'];inputs=streams['inputs']
    checkpoints={c['name']:c for c in run.get('checkpoints',[])}
    windows=[]
    for mode in ('manual','assisted','precision'):
        before,after=checkpoints.get(mode+'-before'),checkpoints.get(mode+'-after')
        if not before or not after:continue
        lower=before['state']['physics_tick'];upper=after['state']['physics_tick']
        selected=[s for s in physics if lower<=s['tick']<=upper]
        selected_render=[s for s in renders if lower<=s['tick']<=upper]
        motions=[s for s in inputs if lower<=s['tick']<=upper and s.get('class')=='InputEventMouseMotion']
        if not selected:continue
        windows.append({'mode':mode,'bounds_ticks':[lower,upper],'physics_samples':len(selected),'render_samples':len(selected_render),'engine_motion_events':len(motions),
            'actual_observed_modes':sorted(set(s['mode'] for s in selected)),
            'alignment_active_samples':sum(s['alignment']['active'] for s in selected),
            'orbit_active_samples':sum(s.get('camera_freelook',False) for s in selected),
            'requested_rotation_magnitude':h.stats(h.length(s['requested_rotation']) for s in selected),
            'hull_orientation_change_from_first_deg':h.stats(angle(selected[0]['hull_quaternion'],s['hull_quaternion']) for s in selected),
            'camera_orientation_change_from_first_deg':h.stats(angle(selected[0]['camera_quaternion'],s['camera_quaternion']) for s in selected),
            'render_camera_orientation_change_from_first_deg':h.stats(angle(selected_render[0]['camera_quaternion'],s['camera_quaternion']) for s in selected_render) if selected_render else {'n':0},
            'engine_event_to_hud_postdraw':h.engine_input_latency(selected_render,motions,min_tick=lower)})
    sample_times=[s['engine_us'] for s in physics];render_times=[s['engine_us'] for s in renders]
    f_events=[];menu_events=[]
    for event in inputs:
        if event.get('class')!='InputEventKey':continue
        code=event.get('physical_keycode');time=event['engine_us']
        i=bisect.bisect_left(sample_times,time);j=bisect.bisect_left(render_times,time)
        before=physics[i-1] if i else {};after=physics[i] if i<len(physics) else {}
        observed=renders[j] if j<len(renders) else {}
        if code==70:
            prior=before.get('alignment') or {};next_state=after.get('alignment') or {}
            f_events.append({'event':event,'prior_active':prior.get('active'),'next_physics_active':next_state.get('active'),
                'next_physics_latched':next_state.get('latched'),'activation_policy':next_state.get('activation_policy'),
                'active_transition_observed':prior.get('active')!=next_state.get('active'),
                'next_observed_physics_tick':after.get('tick'),
                'engine_event_to_next_physics_ms':(after['engine_us']-time)/1000 if after else None})
        if code==77 and event.get('pressed'):
            menu_events.append({'event':event,'prior_physics_active':(before.get('alignment') or {}).get('active'),
                'first_render':compact(observed),'engine_event_to_first_render_ms':(observed['engine_us']-time)/1000 if observed else None})
    checkpoint_rows=[]
    for name,c in checkpoints.items():
        state=c.get('state') or {};latest=c.get('instrumented') or {}
        checkpoint_rows.append({'name':name,'checkpoint_clock':c.get('clock'),'low_frequency_state':compact(state),'latest_physics_context':compact(latest),
            'note':'Physics can be older than the current safety/menu state while paused; these are separate observations.'})
    paused=[s for s in renders if s.get('paused')]
    return {'schema':1,'source':run.get('source'),'laboratory_commit':(run.get('environment') or {}).get('laboratory_commit'),
        'scenario':run.get('scenario'),'status':run.get('status'),'independent_mouse_windows':windows,
        'f_events':f_events,'f_state_change_latency_ms':h.stats(e['engine_event_to_next_physics_ms'] for e in f_events if e['active_transition_observed']),
        'echo_events':sum(e['event'].get('echo',False) for e in f_events),
        'echo_caused_active_transitions':sum(e['event'].get('echo',False) and e['active_transition_observed'] for e in f_events),
        'menu_events':menu_events,'paused_render_samples':len(paused),'paused_render_alignment_active':sum((s.get('alignment') or {}).get('active',False) for s in paused),
        'paused_render_alignment_latched':sum((s.get('alignment') or {}).get('latched',False) for s in paused),
        'checkpoints':checkpoint_rows,
        'limits':['Event-to-next-physics differences are control-state observations on the engine timer, not physical angular settling or human/display latency.',
            'Equal quantized timestamps do not establish zero latency or event/render callback order; the observed clock grid remains relevant.',
            'Pause safety is evaluated using actual rendered and low-frequency state; the frozen latest physics sample can retain an older active state.',
            'Each independence window checks every archived orientation and command, not only its endpoints. This does not prove unobserved combinations or missing streams.',
            'An ordinary browser tab cycle demonstrates the resulting safety state; focus callback timing is unavailable when the browser does not retain a corresponding DOM focus/blur event.']}


if __name__=='__main__':
    path=Path(sys.argv[1]);result=evaluate(json.loads((path/'run.json').read_text()))
    (path/'control-state-review.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ['source','f_events','menu_events','checkpoints','limits']},indent=2))
