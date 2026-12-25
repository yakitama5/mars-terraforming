"""F620〜648 全コマの水平線。物理的な高さの前後を原画から切り出す。"""
import json
import sys
import subprocess
import numpy as np
from encode import OUT,command
from workshop_motion import offshore


def compare(name):
    folder=OUT/name
    config=json.loads((folder/'settings.json').read_text())
    w,h=config['size']
    mode=config['mode']
    step=2 if mode=='preview' else 1
    frames=list(range(619+step,649,step))
    data=[json.loads((folder/f'{n:04}.json').read_text()) for n in frames]
    summary=offshore(data,mode)
    summary.update(source=name,rows=[])
    height=2*round(58*h/720.)
    crops=[]
    for frame in data:
        n=frame['frame']
        ch=frame['hidden']['channel']
        prior=OUT/'s04k05b'/f'{n:04}.json'
        if prior.is_file():
            old=json.loads(prior.read_text())['hidden']['channel']['surface_sha256']
            if ch['near_sha256']!=old:
                raise RuntimeError(('沿岸の波が変化',n))
        edge=ch['horizon']
        y=np.asarray(edge['theory_y_px'])*h/720.
        start=max(0,min(h-height,round(y.mean()-.32*height)))
        rgb=subprocess.check_output(command('-i',folder/f'{n:04}.png','-vf',
            f'crop={w}:{height}:0:{start}','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'))
        crop=np.frombuffer(rgb,'u1').reshape(height,w,3)
        crops.append(crop)
        # 空の帯と旧水面の角が横切った左側を1/20画幅で平滑化。塔、雲、建物の
        # 影響を含むため明暗の変化は記録だけに留め、連続画像を必ず目視する。
        luma=crop[:,:int(.35*w)]@np.array([.2126,.7152,.0722])
        band=luma[:,:luma.shape[1]//7*7].reshape(height,7,-1).mean(axis=2)
        change=abs(np.diff(band,axis=0))
        summary['rows'].append(dict(frame=n,crop_start=start,axis=round(y.mean(),4),
                 max_step=float(change.max()),edge_rows=(change.argmax(axis=0)+start).tolist(),
                 error_px=edge['error_px'],near_verified=prior.is_file()))
    for i in range(0,len(crops),11):
        segment=crops[i:i+11]
        subprocess.run(command('-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{height}','-i','-',
            '-vf',f'tile=1x{len(segment)}:padding=3','-frames:v','1',
            folder/f'horizon_{frames[i]:04}.png'),input=np.stack(segment).tobytes(),check=True)
    print({k:v for k,v in summary.items() if k!='rows'})
    (folder/'horizon.json').write_text(json.dumps(summary,indent=2))


if __name__=='__main__':
    compare(sys.argv[1])
