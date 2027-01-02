"""Independently reconcile buffered observer totals, archive slices and pause gaps."""
import bisect
import json
import os
import sys
from pathlib import Path

repo=Path(os.environ.get('ASTROMECHA_REPO','.'))
sys.path.insert(0,str(repo/'tools/astromecha/gameplay_lab'))
import highrate_analysis as h


def evaluate(run):
    streams=h.extract(run)
    batches=run.get('instrumented_batches') or []
    physics=streams['samples'];renders=streams['renders']
    capture=run.get('observation_capture') or {}
    actual={}
    for key in ['samples','events','frames']:
        value=(run.get('observation') or {}).get(key)
        actual['observation_'+key]=len(value) if isinstance(value,list) else None
    for key in ['highrate_browser_events','highrate_browser_frames','highrate_browser_sync','instrumented_batches']:
        value=run.get(key);actual[key]=len(value) if isinstance(value,list) else None
    expected=capture.get('counts_expected')
    protocol_match=expected==actual if expected is not None else None
    last=batches[-1]['payload'] if batches else {}
    totals=last.get('totals') or {};drops=last.get('drops') or {}
    reconciliation={}
    for key,stream in [('physics','samples'),('render','renders'),('shot','shots'),('collision','collisions'),('input','inputs')]:
        count=len(streams[stream]);declared=totals.get(key);dropped=drops.get(key)
        reconciliation[key]={'archived_rows':count,'last_batch_observed_total':declared,
            'last_batch_drop_count':dropped,
            'rows_plus_drops_equal_observed_total':count+dropped==declared if declared is not None and dropped is not None else None}
    sequences=[b['payload']['batch_sequence'] for b in batches]
    paused=[s for s in renders if s.get('paused',False)]
    paused_times=[s['engine_us'] for s in paused]
    gaps=[]
    for a,b in zip(physics,physics[1:]):
        if b['tick']-a['tick']<=1:
            continue
        left=bisect.bisect_left(paused_times,a['engine_us']);right=bisect.bisect_right(paused_times,b['engine_us'])
        classification='generation_transition' if a.get('generation')!=b.get('generation') else 'pause_associated' if right>left else 'unexplained'
        gaps.append({'previous_tick':a['tick'],'next_tick':b['tick'],'intervening_engine_ticks':b['tick']-a['tick']-1,
            'wall_interval_s':(b['engine_us']-a['engine_us'])/1e6,
            'observed_simulation_increment_s':b['simulation_s']-a['simulation_s'],
            'paused_render_rows_between':right-left,'classification':classification})
    initial=run.get('initial_state') or {};final=run.get('final_workload_state') or run.get('last_state') or {}
    begin,end=initial.get('physics_tick'),final.get('physics_tick')
    selected=[s for s in physics if (begin is None or s['tick']>=begin) and (end is None or s['tick']<=end)]
    clock_start=(run.get('clock_start')or{}).get('browser_ms');clock_end=(run.get('clock_end')or{}).get('browser_ms')
    return {'schema':1,'source':run.get('source'),'laboratory_commit':(run.get('environment')or{}).get('laboratory_commit'),
        'scenario':run.get('scenario'),'script_status':run.get('status'),'observation_error':run.get('observation_error'),
        'capture_protocol_status':capture.get('status'),'highrate_archive_available':bool(batches),
        'capture_counts_expected':expected,'capture_counts_actual':actual,
        'capture_counts_match':protocol_match,'stream_totals_reconciliation':reconciliation,
        'batch_sequences':{'count':len(sequences),'first':sequences[0] if sequences else None,
            'last':sequences[-1] if sequences else None,'duplicate_or_reversed':sum(b<=a for a,b in zip(sequences,sequences[1:])) if sequences else None,
            'missing_sequence_count':sum(max(0,b-a-1) for a,b in zip(sequences,sequences[1:])) if sequences else None},
        'engine_input_sequences':{'count':len(streams['inputs']),
            'missing_sequence_count':sum(max(0,b['sequence']-a['sequence']-1) for a,b in zip(streams['inputs'],streams['inputs'][1:])) if batches else None},
        'workload_bounds':{'initial_tick':begin,'final_tick':end,'final_state_paused':final.get('paused'),
            'capture_state_paused':(run.get('capture_state')or{}).get('paused'),
            'first_archived_physics_tick':physics[0]['tick'] if physics else None,
            'last_archived_physics_tick':physics[-1]['tick'] if physics else None,
            'start_covered':physics[0]['tick']<=begin if physics and begin is not None else None,
            'end_covered_by_physics':physics[-1]['tick']>=end if physics and end is not None else None,
            'workload_browser_wall_s':(clock_end-clock_start)/1000 if clock_start is not None and clock_end is not None else None,
            'legacy_engine_counter_span_s':(end-begin)/60 if begin is not None and end is not None else None,
            'archived_workload_integrated_step_sum_s':sum(s['physics_delta_s'] for s in selected) if selected else None,
            'archived_workload_simulation_clock_span_s':selected[-1]['simulation_s']-selected[0]['simulation_s'] if len(selected)>1 else None},
        'physics_tick_gaps':gaps,'unexplained_gap_count':sum(x['classification']=='unexplained' for x in gaps) if physics else None,
        'paused_render_samples':len(paused) if batches else None,'drop_counters':{'observer':drops if batches else None,'browser':run.get('highrate_browser_drops')},
        'read_only_control_boundary':{key:{'present_samples':sum(key in s for s in physics),'enabled_samples':sum(s.get(key) is True for s in physics),'missing_samples':sum(key not in s for s in physics)} for key in ['automation_enabled','aim_override_enabled']} if physics else None,
        'limits':['Reconciliation covers the last exported batch only; rows still pending inside the engine are not directly observed.',
            'A protocol-complete shallow snapshot proves the selected browser archive was retrieved, not that every possible engine callback occurred.',
            'Pause-associated gaps are classified from independent paused render observations; generation changes are separate. This is not a per-solver-contact or per-physics-substep completeness claim.',
            'Integrated-step sum includes every archived step selected by low-rate initial/end tick bounds; those endpoints can be stale relative to browser clock_start/end.',
            'Engine-counter span can include pause and is not simulation duration.']}


if __name__=='__main__':
    p=Path(sys.argv[1]);report=evaluate(json.loads((p/'run.json').read_text()))
    (p/'archive-integrity-review.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ['source','limits','physics_tick_gaps']},indent=2))
