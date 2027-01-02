"""Descriptive matched-runner overhead review with delivered-input caveats."""
import json
import math
import statistics
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(os.environ.get("ASTROMECHA_REPO", ".")) / "tools/astromecha/gameplay_lab"))
import highrate_analysis as h

root=Path(sys.argv[1])
original=json.loads((root/'overhead-summary.json').read_text())
rows=[]
for condition in original['order']:
    directory=root/condition['id']
    run=json.loads((directory/'run.json').read_text())
    start,end=run['clock_start']['browser_ms'],run['clock_end']['browser_ms']
    first,last=run['initial_state'],run.get('final_workload_state',run['last_state'])
    low=[s for s in run['observation']['samples'] if start<=s['ms']<=end]
    frames=[s for s in run['observation']['frames'] if start<=s['ms']<=end and s['dt']>0]
    row={k:condition[k] for k in ['id','condition','highrate','recorded','status','wall_per_simulation_s','simulation_s','wall_s','shots','field_hits']}
    row.update(source=run['source'],initial_seed=first['field']['seed'],initial_position=first['position'],
        stationary_observation=condition.get('stationary_observation'),
        laboratory_commit=(run.get('environment') or {}).get('laboratory_commit'),
        initial_velocity=first['velocity'],final_position=last['position'],final_velocity=last['velocity'],
        final_aim_cursor=last['aim_cursor'],post_start_lowfreq_samples=len(low),
        post_start_engine_fps_monitor=h.stats(s['state']['fps'] for s in low),
        post_start_browser_raf_interval_ms=h.stats(s['dt'] for s in frames),
        lowfreq_peak_speed_m_s=max((s['state']['speed'] for s in low),default=None),
        observed_lowfreq_main_throttle_samples=sum(s['state']['main_throttle']>0 for s in low))
    if condition['highrate']:
        result,streams,*_=h.analyse(run)
        physics=[s for s in streams['samples'] if first['physics_tick']<=s['tick']<=last['physics_tick']]
        renders=[s for s in streams['renders'] if first['physics_tick']<=s['tick']<=last['physics_tick'] and not s.get('paused')]
        thrust=[s for s in physics if s['requested_throttle']>0]
        w=[s for s in streams['inputs'] if s.get('class')=='InputEventKey' and s.get('physical_keycode')==87]
        held=(w[1]['engine_us']-w[0]['engine_us'])/1e6 if len(w)==2 else None
        row['highrate_detail']={
            'physics_wall_cadence':h.cadence(physics,'engine_us',1e-6,'tick'),
            'physics_simulation_cadence':h.cadence(physics,'simulation_s',1,'tick'),
            'render_cadence':h.cadence(renders,'engine_us',1e-6,'render_frame'),
            'w_engine_input_hold_s':held,
            'actual_requested_main_thrust_ticks':len(thrust),
            'actual_requested_main_thrust_simulation_s':sum(s['physics_delta_s'] for s in thrust),
            'peak_speed_m_s':max((h.length(s['velocity']) for s in physics),default=None),
            'observer_drops':result['observer_drops'],'browser_drops':result['browser_drops'],
            'actual_shots':result['actual_shots'],'actual_shot_hits':result['actual_shot_hits'],
            'clock_calibration':result['clock_calibration'],
            'physics_sample_cost_us':result['physics_sample_cost_us'],
            'batch_encode_cost_us':result['batch_encode_cost_us'],
            'batch_bridge_cost_us':result['batch_bridge_cost_us']}
    rows.append(row)

conditions={}
for label in ['off-unrecorded','on-unrecorded','off-recorded','on-recorded']:
    selected=[r for r in rows if r['condition']==label]
    conditions[label]={
        'runs':len(selected),
        'engine_fps_medians':h.stats(r['post_start_engine_fps_monitor']['median'] for r in selected),
        'wall_per_simulation_s':h.stats(r['wall_per_simulation_s'] for r in selected),
        'browser_raf_p95_ms':h.stats(r['post_start_browser_raf_interval_ms']['p95'] for r in selected),
        'axial_travel_m':h.stats(r['initial_position'][2]-r['final_position'][2] for r in selected),
        'actual_postdraw_hz':h.stats((r.get('highrate_detail',{}).get('render_cadence') or {}).get('achieved_hz_over_span') for r in selected)}

def difference(before,after):
    a=conditions[before]['engine_fps_medians']['median'];b=conditions[after]['engine_fps_medians']['median']
    return {'from':before,'to':after,'fps_monitor_change':b-a,'relative_change_percent':100*(b/a-1)}

report={'schema':1,'source':original['source'],'scenario':original.get('scenario'),'host':original.get('host'),
    'all_stationary_verified':all((r.get('stationary_observation') or {}).get('stationary_verified',False) for r in rows) if original.get('scenario')=='overhead_idle' else None,
    'retrieved_artifact':json.loads((root/'retrieval-receipt.json').read_text()),
    'conditions':conditions,'rows':rows,'descriptive_fps_monitor_effects':[
        difference('off-unrecorded','on-unrecorded'),difference('off-recorded','on-recorded'),
        difference('off-unrecorded','off-recorded'),difference('on-unrecorded','on-recorded')],
    'limitations':original['limitations']+[
        'FPS monitors and browser RAF are separate from actual engine postdraw; high-rate-off conditions have no direct postdraw stream.',
        'Low-rate observer spans are trimmed to recorded clock_start/clock_end; its physical-state publication is still about5Hz and can be stale relative to endpoint clocks.',
        'Nominal pilot scenarios match, but actual ordinary input hold duration can vary with IPC and low-rate state polling. Final positions must not be interpreted as an instrumentation-induced physics change or proof of trajectory equivalence.',
        'Only two runs per condition; percentage effects are descriptive differences of two-run median FPS-monitor values, not confidence intervals or general performance claims.',
        'High-rate-on includes local observer sampling, batched JSON, browser event/RAF storage; marker is disabled, and marker overhead is not isolated in this experiment.']}
(root/'overhead-independent-review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'conditions':conditions,'effects':report['descriptive_fps_monitor_effects'],
    'delivered_thrust':[{k:r[k] for k in ['id','final_position']}|{'highrate':{k:v for k,v in r.get('highrate_detail',{}).items() if k in ['actual_requested_main_thrust_ticks','w_engine_input_hold_s','peak_speed_m_s']}} for r in rows]},indent=2))
