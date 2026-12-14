"""Bounded-memory independent native review of an authenticated browser artifact.

Analysis-only continuation tool; requires the ijson Python package. This script
reads an existing archive and writes its review JSON. It does not modify the
application, pilot inputs, original recording, telemetry, or admission gates.
The exact predecessor was used for the committed baee and f396 native witnesses.
"""
import argparse, hashlib, json, math, sys, zipfile
from pathlib import Path
import ijson
from ijson.common import ObjectBuilder

WANTED=set('source scenario status error control_preset course_initial_state push_observation esdf_contact esdf_reacquisition esdf_reacquisition_preparation esdf_staging_clearance esdf_transverse_staging esdf_normal_attitudes first_contact_measurement first_force_bearing_contact_measurement push_release_measurement reacquisition_contact_measurement cumulative_coast_measurements free_coast_measurement free_coast_observation first_free_coast_observation checks continuous_generation continuous_start_tick continuous_end_tick continuous_duration_simulation_s recoil_observation anchored_tool_attitude recoil_aim_trials excavation_retired_grip cumulative_phases free_flight_approach_measurement esdf_operating_attitudes clock_start clock_end'.split())
def metadata(stream):
    result,key,builder={},None,None
    for prefix,event,value in ijson.parse(stream,use_float=True):
        if prefix=='' and event=='map_key':
            if builder is not None:result[key]=builder.value
            key=value;builder=ObjectBuilder() if key in WANTED else None
        elif prefix=='' and event=='end_map':
            if builder is not None:result[key]=builder.value
            builder=None
        elif builder is not None:builder.event(event,value)
    return result

def norm(v):return math.sqrt(sum(float(x)**2 for x in v))
def arm(row):return (row.get('mechanics',{}).get('arms') or [{}])[0]
def compact(row):
    a=arm(row);c=row.get('arm_course',{})
    return {'tick':row.get('tick'),'generation':row.get('generation'),'velocity_m_s':row.get('velocity'),
            'target_velocity_m_s':c.get('target_velocity_m_s'),'normal_world':c.get('normal_world'),
            'grip':{k:a.get('grip',{}).get(k) for k in ('active','last_event','acquisition_count')},
            'contact_count':a.get('arm',{}).get('contact_count'),
            'contacts':a.get('arm',{}).get('contacts')}

def inspect(archive_path,expected_source,expected_digest,run,artifact):
    with archive_path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    if expected_digest and digest!=expected_digest.removeprefix('sha256:'):raise ValueError('Archive SHA256 differs from API digest')
    with zipfile.ZipFile(archive_path) as archive:
        members=[m for m in archive.infolist() if m.filename=='run.json' or m.filename.endswith('/run.json')]
        if len(members)!=1:raise ValueError('Expected one run.json')
        member=members[0]
        with archive.open(member) as stream:m=metadata(stream)
        if m.get('source',{}).get('commit')!=expected_source:raise ValueError('Source commit mismatch')
        g=m.get('course_initial_state',{}).get('spawn_generation')
        push_tick=m.get('push_observation',{}).get('release_event_tick')
        prep=m.get('esdf_reacquisition_preparation',{})
        start=prep.get('physics_tick');end=m.get('esdf_reacquisition',{}).get('after',{}).get('physics_tick')
        first=None;last=None;push={};coverage=set();source_ticks=0
        coast_requests={k:v for k,v in {'first':m.get('first_free_coast_observation'),'latest':m.get('free_coast_observation')}.items() if v}
        coast_rows={k:{} for k in coast_requests}
        operation_requests={}
        recoil=m.get('recoil_observation') or {}
        if recoil.get('before') and recoil.get('after'):
            operation_requests['anchored_excavation']={'start_tick':recoil['before']['physics_tick'],'end_tick':recoil['after']['physics_tick']}
        for index,record in enumerate(m.get('anchored_tool_attitude') or []):
            if record.get('end_tick') is not None:
                operation_requests['anchored_tool_attitude_'+str(index)]={'start_tick':record['start_tick'],'end_tick':record['end_tick']}
        operation_rows={k:{} for k in operation_requests}
        flight_start=m.get('continuous_start_tick');attitudes=m.get('esdf_operating_attitudes') or []
        flight_end=attitudes[0].get('physics_tick') if attitudes else None
        flight_ticks=set();flight_unknown=0;flight_contact_ticks=0;flight_first_contact=None
        with archive.open(member) as stream:
            for row in ijson.items(stream,'instrumented_batches.item.payload.samples.item',use_float=True):
                if row.get('generation')!=g:continue
                t=row['tick'];source_ticks+=1
                for label,request in operation_requests.items():
                    if request['start_tick']<=t<=request['end_tick']:
                        mechanics=row.get('mechanics',{});selected=arm(row);grip=selected.get('grip',{});arm_state=selected.get('arm',{});wrench=grip.get('last_wrench',{})
                        operation_rows[label][t]={'tick':t,'grip_active':grip.get('active'),'grip_event':grip.get('last_event'),'grip_force_n':norm(wrench.get('delivered_force_n',[0,0,0])),'grip_force_limit_n':grip.get('force_limit_n'),'arm_enabled':arm_state.get('enabled'),'actuator_work_j':arm_state.get('actuator_work_j'),'tool_shooter_impulse_ns':mechanics.get('tool_shooter_impulse_ns'),'tool_material_impulse_ns':mechanics.get('tool_material_impulse_ns'),'closed_mass_kg':mechanics.get('closed_system',{}).get('total_mass_kg')}
                for label,request in coast_requests.items():
                    if request['start_tick']<=t<=request['end_tick']:
                        a=row.get('mechanics',{}).get('assembly',{})
                        coast_rows[label][t]={'tick':t,'assembly':{k:a.get(k) for k in ('body_ids','total_mass_kg','native_contacts_observed','environment_contact_count','active_grips','linear_momentum_ns','external_linear_impulse_ns','external_angular_impulse_world_nms')},'arms_healthy':bool(row.get('mechanics',{}).get('arms')) and all(x.get('arm',{}).get('enabled') is True and x.get('arm',{}).get('body_count')==3 for x in row.get('mechanics',{}).get('arms',[]))}
                if flight_start is not None and flight_end is not None and flight_start<=t<=flight_end:
                    flight_ticks.add(t);assembly=row.get('mechanics',{}).get('assembly',{})
                    if assembly.get('native_contacts_observed') is not True or not isinstance(assembly.get('environment_contact_count'),int):flight_unknown+=1
                    elif assembly['environment_contact_count']!=0:
                        flight_contact_ticks+=1
                        if flight_first_contact is None:flight_first_contact={'tick':t,'environment_contact_count':assembly['environment_contact_count'],'sample':compact(row)}
                if push_tick is not None and push_tick-1<=t<=push_tick:push[t]=compact(row)
                if start is not None and end is not None and start<=t<=end:
                    coverage.add(t)
                    contacts=[c for a in row.get('mechanics',{}).get('arms',[]) for c in a.get('arm',{}).get('contacts',[]) if norm(c.get('impulse_ns',[0,0,0]))>1e-6]
                    if contacts and (first is None or t<first['tick']):
                        estimates=[c.get('previous_tick_estimate',{}) for c in contacts]
                        complete=all(e.get('available') for e in estimates)
                        closing=max((float(e.get('normal_closing_speed_m_s',math.inf)) for e in estimates),default=math.inf)
                        speed=norm(row.get('velocity',[math.inf,0,0]))
                        preceding=norm(last.get('velocity',[math.inf,0,0])) if last and last.get('tick')==t-1 else math.inf
                        first={'tick':t,'hull_speed_m_s':speed,'preceding_hull_speed_m_s':preceding,'maximum_antecedent_normal_closing_m_s':closing,'native_antecedents_complete':complete,'speed_bounds_pass':complete and closing<=.251 and max(speed,preceding)<=.25,'contacts':contacts,'native_sample':compact(row)}
                last=row
        operations={}
        for label,request in operation_requests.items():
            rows=[r for _,r in sorted(operation_rows[label].items())]
            record={**request,'retained_samples':len(rows),'complete':len(rows)==request['end_tick']-request['start_tick']+1,'all_grips_active':bool(rows) and all(r['grip_active'] is True for r in rows),'all_arms_enabled':bool(rows) and all(r['arm_enabled'] is True for r in rows),'maximum_delivered_grip_force_n':max((r['grip_force_n'] for r in rows),default=None),'delivered_grip_force_within_limit':bool(rows) and all(isinstance(r['grip_force_limit_n'],(int,float)) and r['grip_force_n']<=r['grip_force_limit_n']+.01 for r in rows),'first':rows[0] if rows else None,'last':rows[-1] if rows else None}
            if rows:
                for key in ('tool_shooter_impulse_ns','tool_material_impulse_ns'):
                    record[key+'_delta']=[rows[-1][key][i]-rows[0][key][i] for i in range(3)] if rows[0][key] is not None and rows[-1][key] is not None else None
            operations[label]=record
        coasts={}
        expected=m.get('course_initial_state',{}).get('arm_assembly',{})
        for label,request in coast_requests.items():
            rows=[r for _,r in sorted(coast_rows[label].items())];a=[r['assembly'] for r in rows]
            record={'start_tick':request['start_tick'],'end_tick':request['end_tick'],'retained_samples':len(rows),'native_samples_at_admission':request.get('native_samples_at_admission'),'complete':len(rows)==request['end_tick']-request['start_tick']+1 and len(rows)>=181,'all_native_observed_clear':bool(a) and all(x['native_contacts_observed'] is True and x['environment_contact_count']==0 and x['active_grips']==0 for x in a),'all_original_body_ids':bool(a) and len(expected.get('body_ids',[]))>=4 and all(sorted(x['body_ids'] or [])==sorted(expected['body_ids']) for x in a),'all_original_mass':bool(a) and all(isinstance(x['total_mass_kg'],(float,int)) and abs(x['total_mass_kg']-expected.get('total_mass_kg',0))<=.01 for x in a),'all_arms_healthy':bool(rows) and all(r['arms_healthy'] for r in rows)}
            for key in ('linear_momentum_ns','external_linear_impulse_ns','external_angular_impulse_world_nms'):
                record['maximum_'+key+'_change']=max((norm([x[key][i]-a[0][key][i] for i in range(3)]) for x in a),default=math.inf) if all(x[key] is not None for x in a) else math.inf
            record['pass_gate']=all(record[k] for k in ('complete','all_native_observed_clear','all_original_body_ids','all_original_mass','all_arms_healthy')) and record['maximum_linear_momentum_ns_change']<=.5 and record['maximum_external_linear_impulse_ns_change']<=1e-5 and record['maximum_external_angular_impulse_world_nms_change']<=1e-5
            record['samples']=rows
            coasts[label]=record
        prerelease=None
        if push_tick is not None:
            before,after=push.get(push_tick-1),push.get(push_tick)
            prerelease={'release_event_tick':push_tick,'adjacent_samples_retained':bool(before and after),'samples':[v for _,v in sorted(push.items())]}
            if before and after:
                outward=sum((float(before['velocity_m_s'][i])-float(before['target_velocity_m_s'][i]))*float(before['normal_world'][i]) for i in range(3))
                event=after['grip'].get('last_event') or {}
                prerelease.update(outward_m_s=outward,pass_gate=before['grip'].get('active') is True and after['grip'].get('active') is False and event.get('kind')=='released' and event.get('reason')=='operator' and event.get('physics_tick')==push_tick and outward>=.06)
        reacquire={'start_tick':start,'end_tick':end,'retained_unique_native_ticks':len(coverage),'complete':start is not None and end is not None and len(coverage)==end-start+1,'first_force_contact':first}
        summary={k:m.get(k) for k in ('status','scenario','error','control_preset','continuous_generation','continuous_duration_simulation_s','esdf_staging_clearance','esdf_transverse_staging','first_contact_measurement','first_force_bearing_contact_measurement','push_release_measurement','reacquisition_contact_measurement','cumulative_coast_measurements','free_coast_measurement','free_flight_approach_measurement','recoil_observation','anchored_tool_attitude','recoil_aim_trials','excavation_retired_grip','cumulative_phases') if k in m}
        for stage in summary.get('esdf_transverse_staging',[]):
            trace=stage.get('trace',[])
            stage['trace_summary']={'count':len(trace),'first':trace[0] if trace else None,'last':trace[-1] if trace else None}
            stage.pop('trace',None)
        flight={'start_tick':flight_start,'end_tick':flight_end,'native_ticks_retained':len(flight_ticks),'complete':flight_start is not None and flight_end is not None and len(flight_ticks)==flight_end-flight_start+1,'missing_native_observations':flight_unknown,'environment_contact_ticks':flight_contact_ticks,'first_environment_contact':flight_first_contact}
        flight['pass_gate']=flight['complete'] and len(flight_ticks)>0 and flight_unknown==0 and flight_contact_ticks==0
        summary['checks']=[{'case':c.get('case'),'pass':c.get('pass')} for c in m.get('checks',[])]
        return {'provenance':{'source':m['source'],'run':run,'artifact':artifact,'archive_sha256':digest,'archive_bytes':archive_path.stat().st_size,'run_member':member.filename,'run_member_bytes':member.file_size},'summary':summary,'independent_native_review':{'source_generation':g,'native_samples_scanned':source_ticks,'free_flight_approach':flight,'push_release':prerelease,'mechanical_operations':operations,'coasts':coasts,'reacquisition':reacquire}}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--archive',required=True,type=Path);p.add_argument('--source',required=True);p.add_argument('--sha256',default='');p.add_argument('--run',required=True);p.add_argument('--artifact',required=True);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    result=inspect(a.archive,a.source,a.sha256,a.run,a.artifact);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    native=result['independent_native_review'];r=native['reacquisition'];f=r.get('first_force_contact') or {};print(json.dumps({'source':a.source,'status':result['summary'].get('status'),'error':result['summary'].get('error'),'free_flight_approach_pass':native['free_flight_approach']['pass_gate'],'push_release_pass':(native.get('push_release') or {}).get('pass_gate'),'coast_passes':{k:v['pass_gate'] for k,v in native.get('coasts',{}).items()},'reacquisition_coverage':r['complete'],'reacquisition_first_tick':f.get('tick'),'reacquisition_first_speed_bounds_pass':f.get('speed_bounds_pass'),'output':str(a.output)}))
