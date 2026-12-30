"""Blenderで評価した位置の計測。Cycles を起動せずに遮蔽用の距離を用意する。"""
import argparse
from pathlib import Path
import shutil
import subprocess

import plates as p

GROUPS = {
    'ridge': (578, 730, [599, 649, 691, 712, 729]),
    'oat': (731, 916, [735, 756, 798, 858, 892, 900, 912, 916]),
    'run': (917, 1081, [918, 934, 967, 1008, 1023, 1040, 1057, 1078]),
    'exit': (1082, 1084, [1084]),
    'dusk': (1085, 1188, [1085, 1109, 1121, 1146, 1162, 1177])
}


def launch(name, spec):
    low, high, probes = GROUPS[name]
    frames = probes if spec == 'test' else (list(range(low, high+1)) if spec == 'all'
                                           else [int(i) for i in spec.split(',')])
    assert frames and low <= min(frames) <= max(frames) <= high
    sub = 'scene03/motion01/land.blend' if name == 'dusk' else 'scene02/motion01/stage.blend'
    source = p.V4 / sub
    records = []
    for g in frames:
        meta = p.read(p.record(g))
        cam = meta['camera']
        stage = cam.get('stage', cam['frame'])
        assert abs(meta.get('actual_frame', stage) - stage) < .0001
        records.append(dict(G=g, camera=cam, stage=stage, reference=p.sha(p.record(g))))
    root = p.OUT/'projection'
    root.mkdir(parents=True, exist_ok=True)
    cfg = root / f'{name}.json'
    ray = p.library('project.cpp')
    setup = ['tail.py'] if name in ('exit', 'dusk') else []
    scripts = ['project.cpp', 'measure.py', *setup]
    p.save(cfg, dict(name=name, library=ray.name, source=p.sha(source), rows=records,
                     code={k:p.sha(p.HERE/k) for k in scripts}))
    command = [shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender',
               '--factory-startup', '--disable-autoexec', '-b', source, '-t', '4',
               '--python-exit-code', '1']
    for script in [*setup, 'measure.py']:
        command.extend(['-P', p.HERE/script])
    command.extend(['--', cfg])
    with (root/f'{name}.log').open('a') as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('group', choices=[*GROUPS, 'all'])
    parser.add_argument('spec', nargs='?', default='all')
    args = parser.parse_args()
    for group in GROUPS if args.group == 'all' else [args.group]:
        print('距離', group, flush=True)
        launch(group, args.spec)
