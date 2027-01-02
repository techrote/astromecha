"""Separate actual workload clocks, active-interval cadence and archive readback."""
import json
import os
import sys
from pathlib import Path

repo = Path(os.environ.get('ASTROMECHA_REPO', '.'))
sys.path.insert(0, str(repo / 'tools/astromecha/gameplay_lab'))
import highrate_analysis as h


def interval_summary(pairs):
    wall = [(b['engine_us'] - a['engine_us']) / 1e6 for a, b in pairs]
    simulation = [b['simulation_s'] - a['simulation_s'] for a, b in pairs]
    return {
        'intervals': len(pairs), 'wall_interval_sum_s': sum(wall),
        'simulation_increment_sum_s': sum(simulation),
        'observations_per_wall_s': len(pairs) / sum(wall) if sum(wall) > 0 else None,
        'observations_per_simulation_s': len(pairs) / sum(simulation) if sum(simulation) > 0 else None,
        'all_wall_intervals_ms_including_quantized_zeros': h.stats(1000 * value for value in wall),
        'same_timestamp_intervals': sum(value == 0 for value in wall),
        'negative_timestamp_intervals': sum(value < 0 for value in wall),
    }


def evaluate(run):
    streams = h.extract(run)
    first = (run.get('initial_state') or {}).get('physics_tick')
    last = (run.get('final_workload_state') or run.get('last_state') or {}).get('physics_tick')
    def selected(s):
        return (first is None or s['tick'] >= first) and (last is None or s['tick'] <= last)
    physics = [s for s in streams['samples'] if selected(s)]
    renders = [s for s in streams['renders'] if selected(s)]
    physical_pairs = [(a, b) for a, b in zip(physics, physics[1:]) if a['generation'] == b['generation'] and b['tick'] == a['tick'] + 1]
    render_pairs = [(a, b) for a, b in zip(renders, renders[1:]) if a['generation'] == b['generation'] and not a.get('paused') and not b.get('paused')]
    start_clock = (run.get('clock_start') or {}).get('browser_ms')
    end_clock = (run.get('clock_end') or {}).get('browser_ms')
    snap = run.get('capture_snapshot_browser_ms')
    completed = (run.get('observation_capture') or {}).get('completed_browser_ms')
    calibration = h.clock_model(streams['clock_pairs'])
    interval = calibration.get('constant_offset_intersection_ms')
    raw_estimator = calibration.get('offset_browser_minus_engine_ms')
    midpoint = (interval[0] + interval[1]) / 2 if interval is not None else None
    return {
        'schema': 1, 'source': run.get('source'), 'laboratory_commit': (run.get('environment') or {}).get('laboratory_commit'),
        'scenario': run.get('scenario'), 'status': run.get('status'), 'initial_tick': first, 'final_tick': last,
        'workload_browser_wall_s': (end_clock - start_clock) / 1000 if start_clock is not None and end_clock is not None else None,
        'physical_simulation_clock_span_s': physics[-1]['simulation_s'] - physics[0]['simulation_s'] if len(physics) > 1 else None,
        'physical_step_sum_with_both_endpoints_s': sum(s['physics_delta_s'] for s in physics) if physics else None,
        'workload_physics_wall_span_s': (physics[-1]['engine_us'] - physics[0]['engine_us']) / 1e6 if len(physics) > 1 else None,
        'workload_observed_physics_samples': len(physics),
        'workload_observed_render_rows_including_pause': len(renders),
        'consecutive_unpaused_physics_intervals': interval_summary(physical_pairs),
        'adjacent_unpaused_postdraw_intervals': interval_summary(render_pairs),
        'clock_calibration_as_reported': calibration,
        'compatible_offset_interval_midpoint_ms': midpoint,
        'reported_median_midpoint_is_inside_compatible_interval': interval[0] <= raw_estimator <= interval[1] if interval is not None and raw_estimator is not None else None,
        'paused_capture_snapshot_browser_ms': snap,
        'capture_completed_browser_ms': completed,
        'paused_capture_readback_wall_s': (completed - snap) / 1000 if snap is not None and completed is not None else None,
        'capture_state_paused': (run.get('capture_state') or {}).get('paused'),
        'limits': [
            'Workload membership is selected by independently retained low-frequency initial/end tick bounds; those bounds can be slightly older than browser clocks.',
            'Active physics cadence includes only adjacent physical ticks in one generation; paused engine-counter gaps are excluded and separately audited.',
            'Active postdraw cadence uses adjacent archived render rows with both endpoints unpaused; no display scanout or encoded-video frame rate is implied.',
            'Count/sum includes quantized zero-duration adjacent callbacks. Their identity remains distinct; a zero timestamp interval is not an infinitely fast physical step.',
            'Median individual clock-bracket midpoint is an estimator, not guaranteed to lie in the common compatible interval. Use the interval bounds for cross-clock uncertainty.',
            'Archive readback occurs after the ordinary pause and lies outside workload simulation duration. The original recording may include this paused tail.',
        ],
    }


if __name__ == '__main__':
    path = Path(sys.argv[1])
    result = evaluate(json.loads((path / 'run.json').read_text()))
    (path / 'cadence-clock-review.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({
        'scenario': result['scenario'], 'simulation_s': result['physical_simulation_clock_span_s'],
        'active_physics_wall_hz': result['consecutive_unpaused_physics_intervals']['observations_per_wall_s'],
        'active_postdraw_wall_hz': result['adjacent_unpaused_postdraw_intervals']['observations_per_wall_s'],
        'paused_readback_s': result['paused_capture_readback_wall_s'],
        'compatible_offset_midpoint_ms': result['compatible_offset_interval_midpoint_ms'],
    }, indent=2))
