"""Blender付属Pythonとffmpegでフレーム対応、色、PTS、時間差を調べる。"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

import numpy as np
from run import BASE, OUT
from pickup import logs

FF = (BASE/'scene01/ffmpeg.path').read_text().strip()


def command(*args):
    return [FF,'-nostdin','-loglevel','error','-xerror','-y',*args]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decode(mp4,w,h,fps,count,folder):
    data = subprocess.check_output(command('-i',mp4,'-fps_mode','passthrough','-f','framemd5','-')).decode()
    rows = [r.split(',') for r in data.splitlines() if r and not r.startswith('#')]
    if (f'{w}x{h}' not in data or f'1/{fps}\n' not in data or len(rows)!=count
        or any(int(r[2])!=i or int(r[3])!=1 for i,r in enumerate(rows))):
        raise RuntimeError('PTS、枚数、寸法またはfps不一致')
    (folder/'decode.framemd5').write_text(data)
    measures = []
    with subprocess.Popen(command('-i',mp4,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'),stdout=subprocess.PIPE) as proc:
        last = None
        for i in range(count):
            data = proc.stdout.read(w*h*3)
            rgb = np.frombuffer(data,dtype=np.uint8).reshape(h,w,3)
            y = (rgb[:,:,0]*.2126+rgb[:,:,1]*.7152+rgb[:,:,2]*.0722).astype('f')
            measures.append(dict(decoded=i,source=i*(30//fps)+1,mean=float(y.mean()),
                                 white=float((y>=250).mean()),black=float((y<=3).mean()),
                                 delta=None if last is None else float(np.abs(y-last).mean())))
            last = y
        assert not proc.stdout.read(1)
    assert proc.returncode==0
    subprocess.run(command('-i',mp4,'-vf',f"select='eq(n,{count-1})'",'-frames:v','1',folder/'decoded_end.png'),check=True)
    return len(set(r[-1].strip() for r in rows)),measures


def encode(name,count):
    folder = OUT/name
    config = json.loads((folder/'settings.json').read_text())
    w,h = config['size']
    fps = 15 if config['mode']=='preview' else 30
    frames = range(1,count+1,30//fps)
    files = [folder/f'{i:04d}.png' for i in frames]
    times = []
    for i,p in zip(frames,files):
        row = json.loads(p.with_suffix('.json').read_text())
        if row['frame']!=i or row['sha256']!=digest(p):
            raise ValueError(p)
        times.append(row['seconds'])
    logs(folder,files)
    out = OUT/(name+'.mp4')
    with subprocess.Popen(command('-f','image2pipe','-framerate',str(fps),'-c:v','png','-i','-',
            '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
            '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
            '-c:v','libx264','-crf','14','-preset','medium','-movflags','+faststart',out),
            stdin=subprocess.PIPE) as proc:
        for path in files:
            proc.stdin.write(path.read_bytes())
    if proc.returncode:
        raise RuntimeError(out)
    unique, luma = decode(out,w,h,fps,len(files),folder)
    indices = np.linspace(0,len(files)-1,16,dtype=int)
    select = '+'.join(f'eq(n,{i})' for i in indices)
    subprocess.run(command('-i',out,'-vf',f"select='{select}',scale=480:270,tile=4x4",'-frames:v','1',OUT/(name+'.png')),check=True)
    report = dict(mp4=out.name,sha256=digest(out),frames=len(files),unique=unique,size=[w,h],fps=fps,
                  duration_s=len(files)/fps,pts_contiguous=True,mean_s=float(np.mean(times)),
                  total_render_s=sum(times),max_white=max(r['white'] for r in luma),contact=indices.tolist())
    print(report)
    report['luma'] = luma
    report['camera'] = json.loads((folder/'camera.json').read_text())
    (folder/'motion_metrics.json').write_text(json.dumps(report))
    if fps==30:
        state = json.loads((folder/'end_state.json').read_text())
        if 'rail.py' in config['scripts'] and 'column.py' in config['scripts'] and count==718:
            import rail,run_exit
            state['running_exit']=run_exit.extract(folder)
            state['last_exposure']=rail.verify(folder)
            state['field_evaluated']=json.loads((folder/'field_exit.json').read_text())
            state['next_source_frame']=state['field_clock']+state['field_rate']/fps
        state.update(end_png_sha256=digest(files[-1]),decoded_end_sha256=digest(folder/'decoded_end.png'),mp4_sha256=digest(out))
        (folder/'handoff.json').write_text(json.dumps(state,indent=2))
    if unique!=len(files):
        raise RuntimeError('同一復号画を検出')


if __name__ == '__main__':
    encode(sys.argv[1],int(sys.argv[2]))
