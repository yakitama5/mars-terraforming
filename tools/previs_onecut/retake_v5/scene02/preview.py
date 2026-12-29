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
         Path(__file__),'--',folder,selection,mode,'--cycles-device','METAL']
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


def preview(folder,selection,mode):
    import math
    import numpy as np
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import capture as c
    import trajectory

    gate=OUT/'gate04'
    cfg=c.read(gate/'settings.json')
    assert c.digest(Path(c.bpy.data.filepath))==cfg['source']
    for name,sha in cfg['scripts'].items():
        assert c.digest(c.HERE/name)==sha
    here=Path(__file__).resolve()
    if not (folder/here.name).exists():
        c.shutil.copyfile(here,folder/here.name)
    assert c.digest(here)==c.digest(folder/here.name)
    original=trajectory.inspect

    def inspect(sc,handoff,terminal):
        ref=c.read(gate/'terminal.json')['camera']
        rd=sc.render
        assert (rd.resolution_x,rd.resolution_y,rd.resolution_percentage)==(854,480,100)
        py=float(np.float32(854*9/(480*16)))
        assert terminal['pixel_aspect']==[1,py] and ref['pixel_aspect']==[1,1]
        assert terminal.keys()==ref.keys()
        changed={k:[ref[k],v] for k,v in terminal.items() if v!=ref[k]}
        assert set(changed)=={'pixel_aspect','sensor_height_mm','fov_y_rad','projection','projection_error_rad'}
        assert np.argwhere(np.array(terminal['projection'])!=ref['projection']).tolist()==[[1,1]]
        assert terminal['projection_error_rad'][0]==ref['projection_error_rad'][0]
        controls=c.camera_c1.controls(sc.camera)
        expected=handoff['handles']['post']
        measured=c.camera_c1.measured({k:controls[k] for k in expected['channels']},756,.125,30,terminal)
        assert not any(measured['delta'].values())
        differences={}
        for cam,h,rates in [(terminal,36*480*py/854,measured['rates']),(ref,20.25,expected['rates'])]:
            lens=cam['lens_mm']
            assert abs(h-cam['sensor_height_mm'])<1e-12
            assert abs(cam['fov_y_rad']-2*math.atan(h/(2*lens)))<1e-12
            assert abs(cam['projection'][1][1]-2*lens/h)<2*np.spacing(np.float32(2*lens/h))
            for side in ('left','right'):
                rate=rates[side]
                assert abs(rate['fov_y_rad_s']+h*rate['lens_mm_s']/(lens**2+.25*h**2))<1e-12
        for side,r in measured['rates'].items():
            old=expected['rates'][side]
            assert dict(r,fov_y_rad_s=old['fov_y_rad_s'])==old
            differences[side]=r['fov_y_rad_s']-old['fov_y_rad_s']
        # 同一のセンサー高で比較するのは検査用辞書のみ。撮影カメラには一切代入しない。
        normalized=original(sc,handoff,dict(terminal,sensor_height_mm=ref['sensor_height_mm']))
        assert c.json.loads(c.json.dumps(normalized,default=lambda x:x.item()))==c.read(gate/'trajectory.json')
        c.write(folder/'preview_fix.json',dict(scripts={here.name:c.digest(here)},
            gate_settings=c.digest(gate/'settings.json'),changes=changed,
            raw=measured,reference=expected,delta_fov_y_rad_s=differences,
            normalized=normalized['terminal'],trajectory=c.digest(gate/'trajectory.json')))
        return normalized

    trajectory.inspect=inspect
    c.capture(c.bpy.context.scene,folder,selection,mode)


if __name__=='__main__':
    if '--' in sys.argv:
        target,selection,mode=sys.argv[sys.argv.index('--')+1:][:3]
        assert mode=='preview'
        preview(Path(target),selection,mode)
    else:
        assert sys.argv[3]=='preview'
        run(*sys.argv[1:])
