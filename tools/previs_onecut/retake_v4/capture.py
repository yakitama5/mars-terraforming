"""Scene 1 のローカル撮影。原画ごとに両 Metal デバイスの実行ログを要求。"""
import fcntl
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent/'assets'
BASE = ASSETS/'v2_gallery_models/_pipeline_runs'
ROOT = ASSETS/'v4_retake_assets'


def run(scene,take,script):
    folder = ROOT/scene/take
    folder.mkdir(parents=True, exist_ok=True)
    with (ROOT/'render.lock').open('a') as lock, (folder/'cycles.log').open('a') as log:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        cmd = ['/Applications/Blender.app/Contents/MacOS/Blender', '--factory-startup',
               '-b', BASE/scene/'colab_bundle'/f'{scene}.blend', '--debug-cycles',
               '--python-exit-code', '1', '-P', script, '--', folder,
               '--cycles-device', 'METAL']
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as p:
            flags = set()
            for line in p.stdout:
                log.write(line)
                for label in ('Path tracing on:', 'Denoising on:'):
                    if label in line:
                        if '(Metal)' not in line or 'Apple M5 Pro' not in line:
                            p.terminate()
                            raise RuntimeError(line)
                        flags.add(label)
                if line.startswith('SHOT '):
                    log.flush()
                    if len(flags) != 2:
                        p.terminate()
                        raise RuntimeError('Metal の実行記録が不足')
                    flags.clear()
                    print(line.strip(), flush=True)
            if p.wait():
                raise RuntimeError(log.name)
