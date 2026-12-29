"""serial.py の排他内で開始し、Metal実行の証拠を画像ごとに確認する。"""
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
OLD=ROOT/'assets/v4_retake_assets/scene02'
OUT=ROOT/'assets/v5_retake_assets/scene02'


def run(take, selection, mode='still'):
    assert Path(os.environ['MARS_SERIAL_LOCK'])==OUT.parent/'cycles.lock'
    assert take.isidentifier() and mode in ('still','preview','final')
    folder=OUT/take
    folder.mkdir(exist_ok=True,parents=True)
    cmd=['/Applications/Blender.app/Contents/MacOS/Blender','--factory-startup','--disable-autoexec',
         '-b',OLD/'motion01/stage.blend','--debug-cycles','--python-exit-code','1','-P',
         Path(__file__).with_name('scout.py' if selection=='scout' else 'capture.py'),'--',folder,selection,mode,'--cycles-device','METAL']
    with (folder/'cycles.log').open('a') as log:
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as p:
            flags=set()
            for line in p.stdout:
                log.write(line)
                for label in ('Path tracing on:', 'Denoising on:'):
                    if label in line:
                        if '(Metal)' not in line or 'Apple M5 Pro' not in line:
                            p.terminate()
                            raise RuntimeError(line)
                        flags.add(label)
                if line.startswith(('SHOT ','BEGIN_FRAME ','PAD ','READY ','CACHE ','REUSE ')):
                    log.flush()
                    print(line.strip(),flush=True)
                if line.startswith('SHOT '):
                    if len(flags)!=2:
                        p.terminate()
                        raise RuntimeError('Metal 実行記録不足')
                    flags.clear()
            if p.wait():raise RuntimeError(log.name)


if __name__=='__main__':run(*sys.argv[1:])
