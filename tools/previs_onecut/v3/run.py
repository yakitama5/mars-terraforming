"""Mac上の直列実行。python3 v3/run.py scene01 preview p01 all"""
from pathlib import Path
import fcntl
import subprocess
import sys
import re

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/'assets/v2_gallery_models/_pipeline_runs'
OUT = BASE/'v3'
BLENDER = '/Applications/Blender.app/Contents/MacOS/Blender'


def execute(scene, mode, name, frames):
    if not re.fullmatch(r'scene0[1-7]',scene) or not re.fullmatch(r'[a-z0-9_]+',name):
        raise ValueError((scene,name))
    if mode == 'final':
        import json
        from validate import verify
        verify(json.loads((HERE/scene/'review.json').read_text()))
    OUT.mkdir(exist_ok=True)
    folder = OUT/name
    with (OUT/'render.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        source = BASE/scene/'colab_bundle'/f'{scene}.blend'
        cmd = [BLENDER,'--factory-startup','-b',source,'--debug-cycles','--python-exit-code','1',
               '-P',HERE/'render.py','--',mode,folder,frames,'--cycles-device','METAL']
        flags = set()
        with (OUT/f'{name}.log').open('a') as log:
            with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as proc:
                for line in proc.stdout:
                    log.write(line)
                    for label in ('Path tracing on:', 'Denoising on:'):
                        if label in line:
                            if '(Metal)' not in line or 'Apple M5 Pro' not in line:
                                proc.terminate()
                                raise RuntimeError(line)
                            flags.add(label)
                    if line.startswith('FRAME_DONE'):
                        log.flush()
                        if len(flags)!=2:
                            proc.terminate()
                            raise RuntimeError('Metalの利用を確認できません')
                        flags.clear()
                        print(line.strip(),flush=True)
            if proc.returncode:
                raise RuntimeError(log.name)


if __name__ == '__main__':
    execute(*sys.argv[1:])
