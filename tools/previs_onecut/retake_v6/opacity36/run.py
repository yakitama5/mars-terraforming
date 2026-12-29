"""C/01 の物理 F を指定し、前景蒸気・煤の透過率を保存する。"""
from pathlib import Path
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'assets/v6_retake_assets'
BLENDER = '/Applications/Blender.app/Contents/MacOS/Blender'


def frames(spec):
    result = []
    for item in spec.split(','):
        limits = list(map(int, item.split('..')))
        if len(limits) > 2 or not 698 <= limits[0] <= limits[-1] <= 730:
            raise ValueError(item)
        result.extend(range(limits[0], limits[-1] + 1))
    if len(set(result)) != len(result):
        raise ValueError(spec)
    return result


def run(take, spec, mode):
    if not take.isidentifier() or mode not in ('check', 'final'):
        raise ValueError((take, mode))
    final = mode == 'final'
    if final and os.environ.get('MARS_SERIAL_LOCK') != str(OUT / 'cycles.lock'):
        raise RuntimeError('final は retake_v6/serial.py から起動')
    todo = frames(spec)
    folder = OUT / 'opacity36' / take
    folder.mkdir(parents=True, exist_ok=True)
    cmd = [BLENDER, '--factory-startup', '--disable-autoexec', '-b', '--python-exit-code', '1']
    if final:
        cmd.append('--debug-cycles')
    cmd += ['-P', str(HERE / 'extract.py'), '--', str(folder), mode, *map(str, todo)]
    if final:
        cmd += ['--cycles-device', 'METAL']
    path = folder / f'{mode}.log'
    with path.open('a') as log, subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as job:
        print('START', *cmd, file=log)
        metal = False
        done = []
        for line in job.stdout:
            log.write(line)
            if 'Path tracing on:' in line:
                metal = 'Apple M5 Pro' in line and '(Metal)' in line
                if not metal:
                    job.terminate()
                    raise RuntimeError(line)
            if line.startswith(('CHECK ', 'BEGIN ', 'SHOT ', 'RESUME ', 'METAL ')):
                print(line.rstrip(), flush=True)
                log.flush()
                if line.startswith(('SHOT ', 'CHECK ', 'RESUME ')):
                    done.append(int(line.split()[1]))
                    if line.startswith('SHOT ') and not metal:
                        job.terminate()
                        raise RuntimeError(f'Metal の実行記録なし {path}')
        if job.wait() or done != todo:
            raise RuntimeError(f'未完了 {path}')


if __name__ == '__main__':
    run(*sys.argv[1:])
