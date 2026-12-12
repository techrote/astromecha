"""Read-only world-anchor, final heading and release-continuity evidence."""
import json
import math
import os
import sys
from pathlib import Path

repo = Path(os.environ.get('ASTROMECHA_REPO', '.'))
sys.path.insert(0, str(repo / 'tools/astromecha/gameplay_lab'))
import highrate_analysis as h


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def forward(q):
    x, y, z, w = [x / h.length(q) for x in q]
    return [-2 * (x * z + w * y), -2 * (y * z - w * x), -(1 - 2 * (x * x + y * y))]


def vector_angle(a, b):
    return math.degrees(math.acos(max(-1, min(1, dot(a, b) / (h.length(a) * h.length(b))))))


def quaternion_angle(a, b):
    value = h.quaternion_velocity(a, b, 1)
    return math.degrees(h.length(value)) if value is not None else None


def distance(a, b):
    return h.length(h.subtract(a, b)) if a is not None and b is not None else None


def window(rows):
    if not rows:
        return None
    a, b = rows[0], rows[-1]
    return {
        'first_tick': a['tick'], 'last_tick': b['tick'], 'physical_samples': len(rows),
        'simulation_span_s': b['simulation_s'] - a['simulation_s'],
        'wall_span_s': (b['engine_us'] - a['engine_us']) / 1e6,
        'alignment_error_deg': h.stats(math.degrees(s['alignment']['error_rad']) for s in rows),
        'requested_rotation_magnitude': h.stats(h.length(s['requested_rotation']) for s in rows),
        'requested_roll_component': h.stats(s['requested_rotation'][2] for s in rows),
        'hull_angular_speed_rad_s': h.stats(h.length(s['angular_velocity']) for s in rows),
        'angular_velocity_projection_on_hull_forward_rad_s': h.stats(dot(s['angular_velocity'], forward(s['hull_quaternion'])) for s in rows),
        'heading_change_from_first_deg': h.stats(vector_angle(forward(a['hull_quaternion']), forward(s['hull_quaternion'])) for s in rows),
        'full_attitude_change_from_first_deg': h.stats(quaternion_angle(a['hull_quaternion'], s['hull_quaternion']) for s in rows),
        'final_heading_change_deg': vector_angle(forward(a['hull_quaternion']), forward(b['hull_quaternion'])),
        'final_full_attitude_change_deg': quaternion_angle(a['hull_quaternion'], b['hull_quaternion']),
        'world_target_motion_m': h.stats(distance(a['alignment']['target_world'], s['alignment']['target_world']) for s in rows),
        'position_motion_m': h.stats(distance(a['position'], s['position']) for s in rows),
        'physical_speed_m_s': h.stats(h.length(s['velocity']) for s in rows),
        'delivered_torque_magnitude_nm': h.stats(h.length(s['delivered_torque']) for s in rows),
        'main_output': h.stats(s['main_output'] for s in rows),
        'requested_throttle': h.stats(s['requested_throttle'] for s in rows),
        'requested_translation_magnitude': h.stats(h.length(s['requested_translation']) for s in rows),
        'camera_material_intersection_samples': sum(bool(s.get('view_hit_id')) for s in rows),
        'muzzle_material_intersection_samples': sum(bool(s.get('physical_hit_id')) for s in rows),
        'actual_lock_states': sorted(set((s.get('camera_experimental') or {}).get('lock_state', 'unknown') for s in rows)),
        'target_visible_samples': sum(s['alignment'].get('target_visible', False) for s in rows),
    }


def evaluate(run):
    streams = h.extract(run)
    physics = streams['samples']
    groups, current = [], []
    for i, sample in enumerate(physics):
        alignment = sample.get('alignment') or {}
        active = alignment.get('active') and alignment.get('target_retained')
        continuous = not current or (sample['generation'] == current[-1][1]['generation'] and sample['tick'] == current[-1][1]['tick'] + 1)
        if active and continuous:
            current.append((i, sample))
        else:
            if current:
                groups.append(current)
            current = [(i, sample)] if active else []
    if current:
        groups.append(current)
    episodes = []
    for group in groups:
        rows = [s for _, s in group]
        first, last = rows[0], rows[-1]
        inputs = [e for e in streams['inputs'] if first['engine_us'] < e['engine_us'] <= last['engine_us']]
        shots = [s for s in streams['shots'] if first['tick'] <= s['tick'] <= last['tick']]
        first_shot = min((s['engine_us'] for s in shots), default=None)
        before_shot = [s for s in rows if first_shot is None or s['engine_us'] < first_shot]
        final_ten = [s for s in rows if s['simulation_s'] >= last['simulation_s'] - 10]
        final_five = [s for s in rows if s['simulation_s'] >= last['simulation_s'] - 5]
        final_three_prefire = [s for s in before_shot if s['simulation_s'] >= before_shot[-1]['simulation_s'] - 3] if before_shot else []
        after_index = group[-1][0] + 1
        after = physics[after_index] if after_index < len(physics) else None
        release = None
        if after and after['generation'] == last['generation']:
            release = {
                'last_retained_tick': last['tick'], 'next_physics_tick': after['tick'],
                'next_alignment_active': after['alignment']['active'],
                'next_target_retained': after['alignment']['target_retained'],
                'requested_aim_before_px': last.get('aim_screen'), 'requested_aim_after_px': after.get('aim_screen'),
                'requested_aim_step_px': distance(last.get('aim_screen'), after.get('aim_screen')),
                'underlying_free_cursor_before_px': last.get('requested_cursor_screen'),
                'underlying_free_cursor_after_px': after.get('requested_cursor_screen'),
                'free_cursor_after_to_last_anchor_projection_px': distance(after.get('requested_cursor_screen'), last.get('aim_screen')),
                'latest_hud_reticle_step_px': distance(last.get('reticle_screen'), after.get('reticle_screen')),
                'intervening_engine_inputs': [e for e in streams['inputs'] if last['engine_us'] < e['engine_us'] <= after['engine_us']],
            }
        errors = [math.degrees(s['alignment']['error_rad']) for s in rows]
        settling = {}
        for threshold in (1, 0.1):
            last_above = max((i for i, error in enumerate(errors) if error >= threshold), default=-1)
            idx = last_above + 1
            valid = idx < len(rows) and last['simulation_s'] - rows[idx]['simulation_s'] >= 1
            settling[str(threshold)] = {
                'remains_below_to_observed_end_for_at_least_one_second': valid,
                'simulation_s_since_activation': rows[idx]['simulation_s'] - first['simulation_s'] if valid else None,
            }
        episodes.append({
            'initial_target_world': first['alignment']['target_world'],
            'initial_camera_ray_intersects_material': bool(first.get('view_hit_id')),
            'initial_camera_ray_target': first.get('camera_ray_target'),
            'initial_retained_target_to_camera_ray_target_m': distance(first['alignment']['target_world'], first.get('camera_ray_target')),
            'aim_revisions': sorted(set(s['alignment'].get('aim_revision') for s in rows)),
            'target_revisions': sorted(set(s['alignment'].get('target_revision') for s in rows)),
            'initial_error_deg': errors[0], 'final_error_deg': errors[-1],
            'whole_episode': window(rows), 'final_up_to_ten_seconds': window(final_ten),
            'final_up_to_five_seconds': window(final_five),
            'before_first_admitted_shot': window(before_shot),
            'last_up_to_three_seconds_before_first_shot': window(final_three_prefire),
            'intervening_engine_input_count': len(inputs),
            'intervening_engine_inputs': [{k: e.get(k) for k in ('sequence', 'engine_us', 'tick', 'class', 'physical_keycode', 'button', 'button_index', 'pressed', 'relative')} for e in inputs],
            'admitted_shots': len(shots), 'physical_hit_receipts': sum(s.get('hit', False) for s in shots),
            'shot_ids': [s['shot_id'] for s in shots], 'settling_threshold_deg': settling,
            'release_continuity': release,
        })
    return {
        'schema': 1, 'source': run.get('source'), 'laboratory_commit': (run.get('environment') or {}).get('laboratory_commit'),
        'scenario': run.get('scenario'), 'status': run.get('status'), 'retained_episodes': episodes,
        'limits': [
            'A stable retained world point prevents target chasing in the observed window; this does not prove all arbitrary camera/aim combinations.',
            'Heading is the physical hull-forward direction. Full quaternion motion also includes roll, which a forward-direction target need not fully regulate.',
            'Angular-velocity projection is signed about the instantaneous world-space hull-forward direction, not an Euler roll derivative.',
            'Camera and muzzle intersection counts describe observed geometry; a bounded empty-space fallback has no physical material target and is not target-acquisition success.',
            'Release values compare consecutive physical observations; HUD state can be older than the tool request and video/scanout precision is not implied.',
            'Settling retrospectively requires the threshold to remain satisfied through the recorded episode for at least one simulation second.',
        ],
    }


if __name__ == '__main__':
    path = Path(sys.argv[1])
    result = evaluate(json.loads((path / 'run.json').read_text()))
    (path / 'retained-target-review.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'scenario': result['scenario'], 'retained_episodes': [{
        'tick_start': e['whole_episode']['first_tick'], 'tick_end': e['whole_episode']['last_tick'],
        'duration_s': e['whole_episode']['simulation_span_s'], 'target_drift_m': e['whole_episode']['world_target_motion_m'],
        'initial_error_deg': e['initial_error_deg'], 'final_error_deg': e['final_error_deg'],
        'inputs': e['intervening_engine_input_count'], 'shots': e['admitted_shots'],
        'final_heading_change_deg': e['final_up_to_ten_seconds']['final_heading_change_deg'],
        'final_full_attitude_change_deg': e['final_up_to_ten_seconds']['final_full_attitude_change_deg'],
    } for e in result['retained_episodes']]}, indent=2))
