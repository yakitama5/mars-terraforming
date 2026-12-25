"""復号画面の光量差と速度変化を、接続前後の通常の変化と比較する。"""
import subprocess
import sys
import json
import numpy as np
from encode import command, OUT
from edge_motion import measure


def step(a,b,dt):
    first,last=(np.asarray(row['camera_world']) for row in (a,b))
    rotation=last[:3,:3]@np.linalg.inv(first[:3,:3])
    axis=np.array([rotation[2,1]-rotation[1,2],rotation[0,2]-rotation[2,0],rotation[1,0]-rotation[0,1]])
    angle=np.arctan2(np.linalg.norm(axis),np.trace(rotation)-1)
    return dict(velocity_m_s=((last[:3,3]-first[:3,3])/dt).tolist(),
        spin_rad_s=(axis*angle/max(1e-18,dt*np.linalg.norm(axis))).tolist(),
        lens_mm_s=(b['lens_mm']-a['lens_mm'])/dt,
        ev_s=(b['exposure_ev']-a['exposure_ev'])/dt,
        focus_m_s=(b['focus_m']-a['focus_m'])/dt)


def motion(left,right,fps):
    stride=30//fps
    def poses(name):
        rows=json.loads((OUT/name/'camera.json').read_text())['rows']
        return [r for r in rows if (r['frame']-1)%stride==0]
    a,b=poses(left),poses(right)
    four=a[-2:]+b[:2]
    keys=('frame','position_m','rotation_quaternion_wxyz','lens_mm','exposure_ev','focus_m')
    report=dict(poses=[{k:r[k] for k in keys} for r in four])
    previous,through,following=[step(x,y,1/fps) for x,y in zip(four,four[1:])]
    report.update(incoming=previous,seam=through,outgoing=following)
    for attr in ('velocity_m_s','spin_rad_s','ev_s','lens_mm_s'):
        p,q,r=[np.asarray(v[attr]) for v in (previous,through,following)]
        report[attr+'_deviation']=float(np.linalg.norm(q-(p+r)*.5))
    return report


def check(left,right):
    result = OUT/f'{left}_{right}'
    sources = [OUT/f'{stem}.mp4' for stem in (left,right)]
    reports=[json.loads((OUT/stem/'motion_metrics.json').read_text()) for stem in (left,right)]
    w,h=reports[0]['size']
    fps=reports[0]['fps']
    if reports[1]['size']!=[w,h] or reports[1]['fps']!=fps:
        raise ValueError('接続検査は解像度とフレームレートをそろえる')
    # コンテナの継続時間はミリ秒に丸められる。末尾から秒でシークせず復号番号で切る。
    trim = [f"trim=start_frame={reports[0]['frames']-fps}",f"trim=end_frame={fps}"]
    subprocess.run(command('-i',sources[0],'-i',sources[1],
        '-filter_complex',f'[0:v]{trim[0]},setpts=PTS-STARTPTS[a];[1:v]{trim[1]},setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0',
        '-c:v','libx264','-crf','12','-pix_fmt','yuv420p',result.with_suffix('.mp4')),check=True)
    stacked = []
    for i,source in enumerate(sources):
        raw = subprocess.check_output(command('-i',source,'-vf',f'{trim[i]},setpts=PTS-STARTPTS',
            '-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-'))
        stacked.append(np.frombuffer(raw,dtype='uint8').reshape(fps,h,w))
    a,b = stacked
    v = np.concatenate((a[-8:],b[:8])).astype('f')
    d = np.diff(v,axis=0)
    delta = np.mean(np.abs(d),axis=(1,2))
    report = dict(pair=[left,right],source_hashes=[r['sha256'] for r in reports],
                  frame_luma=v.mean(axis=(1,2)).tolist(),
                  fps=fps,size=[w,h],camera=motion(left,right,fps),
                  exact_hold=bool(np.array_equal(a[-1],b[0])),
                  exposure_jump=float(abs(a[-1].mean()-b[0].mean())),
                  white_fraction=(v>=250).mean(axis=(1,2)).tolist(),
                  mean_abs_diff=delta.tolist(),seam=float(delta[7]),
                  velocity_change=[float(np.mean(np.abs(d[j+1]-d[j]))) for j in (6,7)],
                  relative=float(delta[7]/max(.001,np.median(np.delete(delta,7)))))
    optical=measure(v)
    result.with_suffix('.tracking.json').write_text(json.dumps(optical,indent=2))
    report['zones']=optical['zones']
    report['screen_speed_320']=[x['median_speed'] for x in optical['pairs']]
    report['screen_matches']=[x['valid'] for x in optical['pairs']]
    result.with_suffix('.json').write_text(json.dumps(report,indent=2))
    subprocess.run(command('-i',result.with_suffix('.mp4'),'-vf',
        f"select='between(n,{fps-8},{fps+7})',scale=480:270,tile=4x4",'-frames:v','1',result.with_suffix('.png')),check=True)
    return report


def contact(pairs,destination):
    # 左の3枚は前のシーン、右の3枚は次のシーン。境界の前後は同じ倍率で示す。
    from pathlib import Path
    font=Path('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
    inputs=[]
    stacks=[]
    for i,(left,right) in enumerate(pairs):
        src=OUT/f'{left}_{right}.mp4'
        inputs+=['-i',src]
        stacks.append(f"[{i}:v]select='between(n,27,32)',scale=352:198,tile=6x1:padding=2:color=0x171D24,"
            f"pad=iw:ih+32:0:32:color=0x171D24,drawtext=fontfile='{font}':text='SCENE {i+1:02}':"
            f"x=10:y=8:fontsize=16:fontcolor=0xF4C482,drawtext=fontfile='{font}':text='SCENE {i+2:02}':"
            f"x=1070:y=8:fontsize=16:fontcolor=0x9CCADC,drawbox=x=1060:y=0:w=2:h=ih:color=white:t=fill[r{i}]")
    outputs=''.join(f'[r{i}]' for i in range(len(pairs)))
    stacks.append(outputs+(f'vstack=inputs={len(pairs)}' if len(pairs)>1 else 'null')+'[all]')
    subprocess.run(command(*inputs,'-filter_complex',';'.join(stacks),'-map','[all]','-frames:v','1',destination),check=True)


if __name__=='__main__':
    check(*sys.argv[1:])
