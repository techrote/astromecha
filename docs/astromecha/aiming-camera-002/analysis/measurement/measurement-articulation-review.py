"""Geometric review of actually requested, articulation-inhibited firing."""
import json
import math
import os
import sys
from pathlib import Path

repo=Path(os.environ.get('ASTROMECHA_REPO','.'))
sys.path.insert(0,str(repo/'tools/astromecha/gameplay_lab'))
import highrate_analysis as h

KNOWN_DEFAULT_VISUAL_SOURCES=['7d584370ed3580b4ab5fafafabbdf17489a0415f','1fcaeac3b59176b02feb6256f53124c91bdf7beb']
VISUAL_SHA256='9065c687af68bbff77873a9104b0ed43e79854fa18449ebeccadc498d5da4943'

def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def rotate(q,v):
    q=[x/h.length(q) for x in q];u=q[:3];t=[2*x for x in cross(u,v)];uv=cross(u,t)
    return [v[i]+q[3]*t[i]+uv[i] for i in range(3)]
def angle(a,b):return math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(a,b))/h.length(a)/h.length(b)))))

def evaluate(run):
    streams=h.extract(run);samples=[s for s in streams['samples'] if s.get('fire_requested') and s.get('aim_limited')]
    known=(run.get('source') or {}).get('commit') in KNOWN_DEFAULT_VISUAL_SOURCES
    rows=[]
    for s in samples:
        forward=rotate(s['hull_quaternion'],[0,0,-1]);target=s['effective_world_target'];mount=None
        if known:mount=[a+b for a,b in zip(s['position'],rotate(s['hull_quaternion'],[3.15,-1.35,-.65]))]
        rows.append({'tick':s['tick'],'engine_us':s['engine_us'],'simulation_s':s['simulation_s'],
            'limit_deg':s['max_gimbal_deg'],'requested_mount_angle_deg':angle(forward,h.subtract(target,mount)) if mount else None,
            'target_from_actual_muzzle_angle_deg':angle(forward,h.subtract(target,s['muzzle_origin'])),
            'physical_tool_angle_deg':angle(forward,s['physical_ray']),'limited':s['aim_limited'],'eligible':s['fire_eligible'],
            'camera_hit_id':s['view_hit_id'],'physical_hit_id':s['physical_hit_id'],
            'physical_ray_target_miss_distance_m':h.length(cross(h.subtract(target,s['muzzle_origin']),s['physical_ray']))/h.length(s['physical_ray']),
            'actual_muzzle_to_target_range_m':h.length(h.subtract(target,s['muzzle_origin'])),
            'hull_forward':forward,'mount_origin_derived':mount})
    buttons=[e for e in streams['inputs'] if e.get('class')=='InputEventMouseButton' and e.get('button')==1 and e.get('mouse_captured') and e.get('input_armed') and not e.get('menu')]
    return {'schema':1,'source':run.get('source'),'laboratory_commit':(run.get('environment') or {}).get('laboratory_commit'),
        'scenario':run.get('scenario'),'limited_fire_request_samples':len(rows),
        'simulation_step_sum_s':sum(s['physics_delta_s'] for s in samples),'first_tick':rows[0]['tick'] if rows else None,'last_tick':rows[-1]['tick'] if rows else None,
        'all_requested_mount_angles_exceed_limit':all(x['requested_mount_angle_deg']>x['limit_deg'] for x in rows) if rows and known else None,
        'all_selected_samples_limited_and_ineligible':all(x['limited'] and not x['eligible'] for x in rows) if rows else None,
        'actual_admitted_receipts_whole_run':len(streams['shots']),
        'actual_admitted_receipts_during_limited_sample_ticks':sum(any(s['tick']==x['tick'] for x in rows) for s in streams['shots']),
        'requested_mount_angle_deg':h.stats(x['requested_mount_angle_deg'] for x in rows),
        'target_from_actual_muzzle_angle_deg':h.stats(x['target_from_actual_muzzle_angle_deg'] for x in rows),
        'physical_tool_angle_deg':h.stats(x['physical_tool_angle_deg'] for x in rows),
        'physical_ray_target_miss_distance_m':h.stats(x['physical_ray_target_miss_distance_m'] for x in rows),
        'actual_muzzle_to_target_range_m':h.stats(x['actual_muzzle_to_target_range_m'] for x in rows),
        'camera_intersection_present_samples':sum(bool(x['camera_hit_id']) for x in rows),
        'physical_ray_intersection_present_samples':sum(bool(x['physical_hit_id']) for x in rows),
        'admitted_ordinary_engine_left_button_events':buttons,
        'first_row':rows[0] if rows else None,'last_row':rows[-1] if rows else None,
        'default_mount_derivation':{'known_sources':KNOWN_DEFAULT_VISUAL_SOURCES,'source_path':'presentation/astromecha/mecha_visual.gd','sha256':VISUAL_SHA256,
            'local_position_m':[3.15,-1.35,-.65],'no_external_visual_scene_in_known_source_tree':True,'applied_to_this_run':known},
        'limits':['Source-derived mount is a reconstruction from the known default artwork and observed physical hull pose, not a separately captured hardpoint field.',
            'Actual tool direction and muzzle origin are captured. In this limit case the clamped ray can miss requested material and firing is inhibited.',
            'Counts are physics samples with a continuous firing request, not counts of independently attempted shots.',
            'This qualifies only exercised articulation cases; receipt absence requires separate complete-archive reconciliation. It does not prove every arc boundary or obstructed case.']}

if __name__=='__main__':
    path=Path(sys.argv[1]);r=evaluate(json.loads((path/'run.json').read_text()));(path/'out-of-arc-positive-control.json').write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps({k:v for k,v in r.items() if k not in ['source','first_row','last_row','admitted_ordinary_engine_left_button_events','limits']},indent=2))
