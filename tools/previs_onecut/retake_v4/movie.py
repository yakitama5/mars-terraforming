"""30fps 原画の MP4 化と検査。Blender 同梱 Python。入力の SHA と Metal ログを確認する。"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from capture import ASSETS, BASE, ROOT

FF = (BASE/'scene01/ffmpeg.path').read_text().strip()
FFMPEG = [FF, '-y', '-nostdin', '-xerror', '-loglevel', 'error']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path,data):
    path.write_text(json.dumps(data,indent=1,ensure_ascii=False,allow_nan=False))


def audit(folder,count):
    settings = json.loads((folder/'settings.json').read_text())
    for key, value in settings['scripts'].items():
        p = ASSETS.parent/key
        if (folder/'code'/p.name).exists():
            p = folder/'code'/p.name
        if digest(p)!=value:
            raise ValueError(p)
    if settings['fps']!=30 or settings['shutter']!=.5 or settings['position']!='CENTER' or settings['color']!='AgX':
        raise ValueError(settings)
    marks = set()
    shots = {}
    for lineno, line in enumerate((folder/'cycles.log').read_text().splitlines(),1):
        for token in ('Path tracing on:', 'Denoising on:'):
            if token in line:
                if 'Apple M5 Pro' not in line or '(Metal)' not in line:
                    raise ValueError(line)
                marks.add(token)
        if 'Type: OpenImageDenoise' in line:
            marks.add('OIDN')
        if line.startswith('SHOT '):
            group, name = line.split()[1:3]
            if len(marks)!=3:
                raise ValueError(line)
            shots[group,name] = lineno
            marks.clear()
    frames = []
    for f in range(1,count+1):
        img = folder/'frames'/f'{f:04}.png'
        row = json.loads(img.with_suffix('.json').read_text())
        if row['frame']!=f or digest(img)!=row['sha256'] or not row['motion_blur']:
            raise ValueError(img)
        row['log_line'] = shots['frames',str(f)]
        if 'area' in row:
            area = img.with_suffix('.exr')
            if digest(area)!=row['area']['sha256']:
                raise ValueError(area)
            row['area']['log_line'] = shots['area',area.name]
        frames.append(row)
    if len(list((folder/'frames').glob('*.png')))!=count or len(set(r['sha256'] for r in frames))!=count:
        raise ValueError('原画の枚数不一致または重複')
    save(folder/'qa/capture.json',dict(settings=digest(folder/'settings.json'),
         log=digest(folder/'cycles.log'), camera=digest(folder/'camera.json'),
         frame_count=count,area_count=sum('area' in x for x in frames),frames=frames))
    return settings, frames


def luma(data,w,h):
    rgb = np.frombuffer(data,dtype=np.uint8).reshape(h,w,3).astype('f')
    return rgb[:,:,0]*.2126+rgb[:,:,1]*.7152+rgb[:,:,2]*.0722


def decode(file, folder, size, count, original):
    w,h = size
    qa = folder/'qa'
    proc = subprocess.run([*FFMPEG,'-loglevel','info','-i',file,'-vf','showinfo',
                           '-fps_mode','passthrough','-f','framemd5','-'],
                          capture_output=True,check=True,text=True)
    (qa/'showinfo.log').write_text(proc.stderr)
    (qa/'decode.framemd5').write_text(proc.stdout)
    from fractions import Fraction
    sar = Fraction(16*h,9*w)
    if f'SAR {sar.numerator}:{sar.denominator} DAR 16:9' not in proc.stderr:
        raise ValueError('画素比・表示比が不一致')
    rows = [line.split(',') for line in proc.stdout.splitlines() if line and line[0]!='#']
    if len(rows)!=count or len({r[-1] for r in rows})!=count or '#tb 0: 1/30' not in proc.stdout or f'{w}x{h}' not in proc.stdout:
        raise ValueError('フレーム数、固有枚数、fps、寸法を照合できません')
    if any(int(row[2])!=i or int(row[3])!=1 for i,row in enumerate(rows)):
        raise ValueError('復号時刻に欠落または重複あり')
    pts = re.findall(r'n:\s*([0-9]+) pts:\s*([0-9]+) pts_time:([^ ]+)',proc.stderr)
    if len(pts)!=count or any(int(i)!=k or abs(float(t)-k/30)>.0001 for k,(i,p,t) in enumerate(pts)):
        raise ValueError('コンテナのPTS不一致')
    if proc.stderr.count('color_range:tv color_space:bt709 color_primaries:bt709 color_trc:iec61966-2-1')!=count:
        raise ValueError('色空間不一致')
    stream = ['-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    samples = []
    with subprocess.Popen([*FFMPEG,'-i',file,*stream],stdout=subprocess.PIPE) as video, \
         subprocess.Popen([*FFMPEG,'-framerate','30','-start_number','1','-i',original,*stream],stdout=subprocess.PIPE) as png:
        before = ref = None
        for k,row in enumerate(rows):
            raw = video.stdout.read(w*h*3)
            current = luma(raw,w,h)
            source = luma(png.stdout.read(w*h*3),w,h)
            err = np.abs(current-source)
            samples.append(dict(frame=k+1, decoded=k, pts=int(pts[k][1]),time_s=k/30,
                md5=row[-1].strip(),rgb_sha256=hashlib.sha256(raw).hexdigest(),mean=float(current.mean()),
                mae=float(err.mean()),max_error=float(err.max()),src_mean=float(source.mean()),
                src_delta=None if k==0 else float(np.abs(source-ref).mean()),
                delta=None if k==0 else float(np.abs(current-before).mean())))
            before,ref = current,source
        if video.stdout.read(1) or png.stdout.read(1):
            raise ValueError('余剰フレーム')
    if video.returncode or png.returncode or len({m['rgb_sha256'] for m in samples})!=count:
        raise ValueError('デコードに失敗または重複')
    save(qa/'decoded.json',samples)
    return samples


def encode(folder,count,crf=8):
    (folder/'qa').mkdir(exist_ok=True)
    settings,frames = audit(folder,count)
    w,h = settings['size']
    original = folder/'frames/%04d.png'
    name = f'{folder.parent.name}_{h}p30_{folder.name}.mp4'
    target = folder/name
    if target.exists():
        raise FileExistsError(target)
    pending = folder/'pending.mp4'
    cmd = [*FFMPEG,'-framerate','30','-start_number','1','-i',original,
          '-vf',f'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=ratio={16*h}/{9*w}:max=10000',
          '-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1',
          '-c:v','libx264','-preset','medium','-crf',str(crf),'-movflags','+faststart',pending]
    save(folder/'qa/encode.json',dict(command=list(map(str,cmd)),ffmpeg=digest(Path(FF)),script=digest(Path(__file__))))
    subprocess.run(cmd,check=True)
    samples = decode(pending,folder,(w,h),count,original)
    report = dict(mp4=name,sha256=digest(pending),size=[w,h],fps=30,duration_s=count/30,
                  count=count,unique=len(set(s['md5'] for s in samples)),color='bt709 matrix and primaries, iec61966-2-1 transfer, tv yuv420p',
                  pts_contiguous=True,crf=crf,mean_mae=float(np.mean([s['mae'] for s in samples])),
                  seconds_per_frame=float(np.mean([s['seconds'] for s in frames])),
                  end_sha256=frames[-1]['sha256'],decode_sha256=digest(folder/'qa/decoded.json'),
                  capture_sha256=digest(folder/'qa/capture.json'))
    save(folder/'movie.json',report)
    pending.replace(target)
    print(report)


if __name__=='__main__':
    scene,take,count = sys.argv[1:]
    if not re.fullmatch('scene0[1-7]',scene) or not re.fullmatch('(preview|final)[0-9]{2}',take):
        raise ValueError(sys.argv)
    encode(ROOT/scene/take,int(count))
