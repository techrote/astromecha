"""Physical receipt geometry versus three explicitly distinct screen endpoints."""
import json
import math
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(os.environ.get("ASTROMECHA_REPO", ".")) / "tools/astromecha/gameplay_lab"))
import highrate_analysis as h


def distance(a,b):
    return h.length(h.subtract(a,b)) if a is not None and b is not None else None


def evaluate(run):
    streams=h.extract(run)
    rows=[]
    for shot in streams['shots']:
        impact=shot.get('completed_impact')
        actual=shot.get('completed_impact_projected')
        firing=shot.get('firing_origin')
        receipt=shot.get('receipt') or {}
        ray=shot.get('physical_ray')
        vector=h.subtract(impact,firing) if impact is not None and firing is not None else None
        direction_error=None
        if vector is not None and ray is not None and h.length(vector)>0 and h.length(ray)>0:
            cosine=sum(x*y for x,y in zip(vector,ray))/(h.length(vector)*h.length(ray))
            direction_error=math.degrees(math.acos(max(-1,min(1,cosine))))
        camera_hit=shot.get('view_hit_id');muzzle_hit=shot.get('physical_hit_id')
        rows.append({'shot_id':shot['shot_id'],'physics_tick':shot['tick'],
            'hit':shot.get('hit',False),'ray_hit':shot.get('ray_hit',False),
            'reason':shot.get('reason'),'asteroid_id':receipt.get('asteroid_id'),
            'retained_world_target':shot.get('retained_world_target',False),
            'requested_aim_screen':shot.get('aim_screen'),
            'last_hud_reticle_screen':shot.get('reticle_screen'),
            'underlying_free_cursor_screen':shot.get('requested_cursor_screen'),
            'completed_impact_projected':actual,
            'requested_aim_error_px':distance(actual,shot.get('aim_screen')),
            'last_hud_reticle_error_px':distance(actual,shot.get('reticle_screen')),
            'underlying_free_cursor_distance_px':distance(actual,shot.get('requested_cursor_screen')),
            'predicted_muzzle_intersection_to_completed_impact_m':distance(shot.get('physical_ray_point'),impact),
            'snapshot_muzzle_to_receipt_firing_origin_m':distance(shot.get('muzzle_origin'),firing),
            'physical_range_m':distance(firing,impact),'physical_ray_to_impact_angle_deg':direction_error,
            'camera_ray_collider_id':camera_hit,'muzzle_ray_collider_id':muzzle_hit,
            'camera_muzzle_collider_correspondence':camera_hit==muzzle_hit if camera_hit and muzzle_hit else None,
            'newly_excavated_mass_kg':receipt.get('newly_excavated_mass_kg'),
            'reworked_mass_kg':receipt.get('reworked_mass_kg')})
    groups={}
    for name,flag in [('ordinary_free_aim',False),('retained_world_anchor',True)]:
        selected=[r for r in rows if r['retained_world_target']==flag]
        groups[name]={'admitted_shots':len(selected),'physical_hit_receipts':sum(r['hit'] for r in selected),
            'camera_muzzle_collider_correspondence':{
                'same':sum(r['camera_muzzle_collider_correspondence'] is True for r in selected),
                'different':sum(r['camera_muzzle_collider_correspondence'] is False for r in selected),
                'unavailable':sum(r['camera_muzzle_collider_correspondence'] is None for r in selected)}}
        for key in ['requested_aim_error_px','last_hud_reticle_error_px','underlying_free_cursor_distance_px',
                    'predicted_muzzle_intersection_to_completed_impact_m','snapshot_muzzle_to_receipt_firing_origin_m',
                    'physical_range_m','physical_ray_to_impact_angle_deg']:
            groups[name][key]=h.stats(r[key] for r in selected)
    return {'schema':1,'source':run.get('source'),'scenario':run.get('scenario'),'script_status':run.get('status'),
        'groups':groups,'shots':rows,'limited_physics_samples':sum(s.get('aim_limited',False) for s in streams['samples']),
        'limited_and_fire_requested_samples':sum(s.get('aim_limited',False) and s.get('fire_requested',False) for s in streams['samples']),
        'inhibited_eligibility_samples':sum(s.get('fire_requested',False) and not s.get('fire_eligible',True) for s in streams['samples']),
        'limitations':['Requested aim equals the projected retained anchor in F+R; it can intentionally differ from the underlying free cursor.',
            'HUD reticle snapshot is the latest engine HUD state, not an optically detected display pixel or a guaranteed physical scanout instant.',
            'Completed physical receipt projection uses the camera at synchronous receipt observation; it is not a pixel-level measurement from encoded video.',
            'Matching camera/muzzle collider identity is a correspondence proxy, not externally specified target-acquisition proof.',
            'No limited fire-request samples means out-of-arc shot inhibition was not exercised, even if all admitted shots were eligible.',
            'Floating-point geometric residuals below a pixel do not establish physical mouse-device accuracy or display precision.']}


if __name__=='__main__':
    p=Path(sys.argv[1]);report=evaluate(json.loads((p/'run.json').read_text()))
    (p/'physical-shot-correspondence.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'scenario':report['scenario'],'groups':report['groups'],
        'limited_and_fire_requested_samples':report['limited_and_fire_requested_samples']},indent=2))
