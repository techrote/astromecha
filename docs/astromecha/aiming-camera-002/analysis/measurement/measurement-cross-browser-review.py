"""Compare the common no-input prefix of two actual held-alignment episodes."""
import hashlib
import json
import math
import os
import sys
from pathlib import Path

repo = Path(os.environ.get('ASTROMECHA_REPO', '.'))
sys.path.insert(0, str(repo / 'tools/astromecha/gameplay_lab'))
import highrate_analysis as h


def episode(streams):
    selected = []
    for row in streams['samples']:
        active = row['alignment']['active'] and row['alignment']['activation_policy'] == 'hold'
        if active:
            selected.append(row)
        elif selected:
            break
    return selected


def evaluate(first_path, second_path):
    raw = [path / 'run.json' for path in (first_path, second_path)]
    runs = [json.loads(path.read_text()) for path in raw]
    streams = [h.extract(run) for run in runs]
    episodes = [episode(stream) for stream in streams]
    count = min(map(len, episodes))
    if count < 2:
        raise ValueError('Both runs must contain actual held-alignment samples.')
    selected = [rows[:count] for rows in episodes]
    a, b = selected
    input_counts = [sum(rows[0]['engine_us'] < event['engine_us'] <= rows[-1]['engine_us'] for event in stream['inputs']) for rows, stream in zip(selected, streams)]
    assert input_counts == [0, 0], 'Intervening actual input makes this prefix comparison unsuitable.'
    assert runs[0]['source']['commit'] == runs[1]['source']['commit'], 'Application identity differs.'
    relative_delta = max(abs((x['simulation_s'] - a[0]['simulation_s']) - (y['simulation_s'] - b[0]['simulation_s'])) for x, y in zip(a, b))
    assert relative_delta < 1e-8, 'Simulation sample clocks do not correspond.'
    return {
        'schema': 1, 'sources': {'firefox': runs[0]['source'], 'chromium': runs[1]['source']},
        'laboratory_commit': (runs[0].get('environment') or {}).get('laboratory_commit'),
        'raw_run_sha256': {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in zip(('firefox', 'chromium'), raw)},
        'aligned_by': 'first actually active held-F physics sample; no subsequent input before paired horizon',
        'samples_compared': count, 'common_simulation_span_s': a[-1]['simulation_s'] - a[0]['simulation_s'],
        'firefox_active_samples': len(episodes[0]), 'chromium_active_samples': len(episodes[1]),
        'maximum_relative_simulation_clock_difference_s': relative_delta,
        'alignment_error_difference_deg': h.stats(abs(math.degrees(x['alignment']['error_rad'] - y['alignment']['error_rad'])) for x, y in zip(a, b)),
        'hull_quaternion_difference_deg': h.stats(math.degrees(h.length(h.quaternion_velocity(x['hull_quaternion'], y['hull_quaternion'], 1))) for x, y in zip(a, b)),
        'rotation_command_difference': h.stats(h.length(h.subtract(x['requested_rotation'], y['requested_rotation'])) for x, y in zip(a, b)),
        'torque_difference_nm': h.stats(h.length(h.subtract(x['delivered_torque'], y['delivered_torque'])) for x, y in zip(a, b)),
        'initial_pose_difference_m': h.length(h.subtract(a[0]['position'], b[0]['position'])),
        'initial_target_difference_m': h.length(h.subtract(a[0]['alignment']['target_world'], b[0]['alignment']['target_world'])),
        'intervening_engine_input_events': dict(zip(('firefox', 'chromium'), input_counts)),
        'limits': [
            'This short identical-source held-alignment subinterval begins from a stationary identical pose and target; later manual intervention and firing have different delivered inputs and are not trajectory-matched.',
            'Timing is indexed by actual physics sample order/simulation time, not encoded-video frames or browser wall time.',
            'This comparison is a reproducible near-equality observation on two hosted runs, not a statistical guarantee across machines or arbitrary starting states.',
        ],
    }


if __name__ == '__main__':
    result = evaluate(Path(sys.argv[1]), Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({key: result[key] for key in ('samples_compared', 'common_simulation_span_s', 'alignment_error_difference_deg', 'hull_quaternion_difference_deg')}, indent=2))
