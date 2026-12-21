"""復号画面の光量差と速度変化を、接続前後の通常の変化と比較する。"""
import subprocess
import sys
import json
import numpy as np
from encode import command, OUT


def check(left,right,w=1280,h=720,fps=30):
    result = OUT/f'{left}_{right}'
    sources = [OUT/f'{stem}.mp4' for stem in (left,right)]
    subprocess.run(command('-sseof','-1','-i',sources[0],'-t','1','-i',sources[1],
        '-filter_complex','[0:v]setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0',
        '-c:v','libx264','-crf','12','-pix_fmt','yuv420p',result.with_suffix('.mp4')),check=True)
    stacked = []
    for i,source in enumerate(sources):
        args = ['-sseof','-1','-i',source] if not i else ['-i',source,'-t','1']
        raw = subprocess.check_output(command(*args,'-pix_fmt','gray','-f','rawvideo','-'))
        stacked.append(np.frombuffer(raw,dtype='uint8').reshape(fps,h,w))
    a,b = stacked
    v = np.concatenate((a[-8:],b[:8])).astype('f')
    d = np.diff(v,axis=0)
    delta = np.mean(np.abs(d),axis=(1,2))
    report = dict(pair=[left,right],frame_luma=v.mean(axis=(1,2)).tolist(),
                  mean_abs_diff=delta.tolist(),seam=float(delta[7]),
                  velocity_change=[float(np.mean(np.abs(d[j+1]-d[j]))) for j in (6,7)],
                  relative=float(delta[7]/max(.001,np.median(np.delete(delta,7)))))
    result.with_suffix('.json').write_text(json.dumps(report,indent=2))
    subprocess.run(command('-i',result.with_suffix('.mp4'),'-vf',
        f"select='between(n,{fps-8},{fps+7})',scale=480:270,tile=4x4",'-frames:v','1',result.with_suffix('.png')),check=True)


if __name__=='__main__':
    check(*sys.argv[1:])
