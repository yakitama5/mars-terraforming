"""v4 の草原から夕景への連続区間を章別に撮影する。"""
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
OLD = BASE/'assets/v4_retake_assets'
ROOT = BASE/'assets/v6_retake_assets'
BLENDER = '/Applications/Blender.app/Contents/MacOS/Blender'
SOURCES = {'S2': OLD/'scene02/motion01/stage.blend', 'S3': OLD/'scene03/motion01/land.blend'}
LIMITS = {'S2': range(739,757), 'S3': range(1,104)}


def parse(spec):
    result = {}
    for group in spec.split(';'):
        key, values = group.split(':')
        frames = []
        for item in values.split(','):
            if '..' in item:
                a,b = map(int,item.split('..'))
                if a>b:
                    raise ValueError(item)
                frames.extend(range(a,b+1))
            else:
                frames.append(int(item))
        if key in result or len(set(frames))!=len(frames) or not set(frames)<=set(LIMITS[key]):
            raise ValueError(group)
        result[key] = sorted(frames)
    return result


def shoot(folder,frames,mode):
    folder.mkdir(parents=True,exist_ok=True)
    cmd = [BLENDER,'--factory-startup','--disable-autoexec','-b',SOURCES[folder.name]]
    if mode=='final':
        cmd.append('--debug-cycles')
    cmd += ['--python-exit-code','1','-P',HERE/'capture.py','--',folder,','.join(map(str,frames)),mode]
    if mode=='final':
        cmd += ['--cycles-device','METAL']
    filename = folder/('cycles.log' if mode=='final' else 'dry.log')
    with filename.open('a') as log, subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
            env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),text=True) as proc:
        completed = []
        flags = set()
        try:
            for line in proc.stdout:
                log.write(line)
                if line.startswith(('MATCH ','BEGIN_FRAME ','SHOT ','RESUME ','DRY ','VERIFIED ','METAL_ONLY')):
                    print(folder.name,line.strip(),flush=True)
                    log.flush()
                if line.startswith('BEGIN_FRAME '):
                    flags.clear()
                for label in ('Path tracing on:', 'Denoising on:'):
                    if label in line:
                        if '(Metal)' not in line or 'Apple M5 Pro' not in line:
                            raise RuntimeError(line)
                        flags.add(label)
                if 'Type: OpenImageDenoise' in line:
                    flags.add('OIDN')
                if line.startswith('SHOT '):
                    if mode!='final' or len(flags)!=3:
                        raise RuntimeError((filename,flags))
                    # 実機の証跡が揃った画像のみ再開対象にする。
                    record = folder/'frames'/f'{int(line.split()[1]):04}.json'
                    record.with_suffix('.pending').replace(record)
                if line.startswith(('SHOT ','RESUME ','DRY ')):
                    completed.append(int(line.split()[1]))
            if proc.wait() or completed!=frames:
                raise RuntimeError((filename,completed))
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
            raise


if __name__=='__main__':
    take,spec,mode = sys.argv[1:]
    if not take.isidentifier() or mode not in ('dry','check','final'):
        raise ValueError(sys.argv)
    if mode=='final' and os.environ.get('MARS_SERIAL_LOCK')!=str(ROOT/'cycles.lock'):
        raise RuntimeError('要 retake_v6/serial.py')
    for key,frames in parse(spec).items():
        shoot(ROOT/'heritage38'/take/key,frames,mode)
