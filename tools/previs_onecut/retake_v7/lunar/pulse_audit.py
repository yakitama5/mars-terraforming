"""同じカメラ、同じ露光で飛砂を除いた対照。効果と露光の変化を別に比較する。"""
import json
import sys

import cv2
import numpy as np

import pulse
from pulse_reference import CONTROL, FRAMES
from quality import ASSETS, sha, read, view, stamp


HOME=ASSETS/'scene06'
INITIAL=HOME/'Retreat01'


def luminance(image,width):
    if width!=1280:
        image=cv2.resize(image,(width,width*9//16),interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(image,cv2.COLOR_RGB2GRAY).astype('f')


def delta(image,reference,width):
    # 露光の違う2枚を直接引かない。地面への影の変化と、サンプル・デノイズの誤差も含む。
    a,b=[luminance(im,width) for im in (image,reference)]
    d=a-b
    high=d-cv2.GaussianBlur(d,(0,0),1.7)
    return dict(mean=float(d.mean()),rms=float(np.sqrt(np.mean(d*d))),
                tail=float(np.percentile(abs(d),99.5)),pixels_over_12=int((abs(d)>12).sum()),
                high_rms=float(np.sqrt(np.mean(high*high))))


def collect(folder,f):
    key=f'{f:04}.png'
    positive,a=view(folder/'frames'/key)
    clear,b=view(folder/'nodust'/key)
    assert a['identity']==b['identity']==sha(folder/'camera.json')
    assert a['variant']=='main' and b['variant']=='nodust'
    assert a['frame']==b['frame']==f and a['G']==b['G']==2280+f
    assert a['body']['dust']['sha'] and not b['body']['dust']['sha']
    assert a['body']['dust']['count']==b['body']['dust']['count']
    assert a['optics']==b['optics'] and a['camera']==b['camera']
    for k in a['body'].keys()-{'dust'}:
        assert a['body'][k]==b['body'][k],k
    trial=read(INITIAL/'frames'/key.replace('.png','.json'))
    for field in ('body','camera','samples','optics'):
        assert a[field]==trial[field],(f,field)
    report=dict(sha=a['sha256'],control=b['sha256'],reference=trial['sha256'],
                sec=a['seconds'],mobile=delta(positive,clear,240),native=delta(positive,clear,1280))
    return positive,clear,report


def exposure(folder,f):
    row=read(folder/f'response/{f:04}.json')
    assert row['frame']==f and row['shutter']==.5
    curve=np.array(row['profile'])
    assert np.max(abs(curve-np.array(pulse.profile(f))))<1.e-9
    assert np.max(abs(curve[::-1,1]-curve[:,1]))<1.e-10
    t=(np.arange(2048)+.5)/2048
    weights=np.interp(t,*curve.T)
    # 標準偏差だけを矩形シャッターの角度に換算した値。実際の開口は常に180°。
    angle=180.*np.sqrt(12.*np.average((t-.5)**2,weights=weights))
    return dict(F=f,equivalent_deg=float(angle),curve=curve.tolist())


def proof(take,trial):
    assert take.startswith('Retreat') and take.isidentifier() and take not in (INITIAL.name,CONTROL)
    folder=HOME/take
    dest=folder/'qc'
    dest.mkdir(exist_ok=True)
    profiles=[exposure(folder,f)for f in range(97,111 if trial else 179)]
    frames=[]
    panels=[]
    for f in FRAMES:
        a,off_a,old=collect(HOME/CONTROL,f)
        b,off_b,new=collect(folder,f)
        frames.append(dict(F=f,G=f+2280,uniform=old,weighted=new))
        old_image,_=view(INITIAL/'frames'/f'{f:04}.png')
        gap=cv2.absdiff(a,old_image)
        assert gap.mean()<.20,(f,gap.mean())
        old['repeat_mae']=float(gap.mean())
        cell=[]
        for title,im in [('Uniform',a),('Centre',b),('No ejecta',off_b),
                         ('Change x3',cv2.multiply(cv2.absdiff(b,off_b),(3.,3.,3.,0.)))]:
            small=cv2.resize(im,(320,180),interpolation=cv2.INTER_AREA)
            stamp(small,f'F{f} {title}',8,22)
            cell.append(small)
        panels.append(np.hstack(cell))
    result=dict(take=take,reference=INITIAL.name,control=CONTROL,trial=trial,profiles=profiles,
                pairs=frames,test='同じ感度で飛砂だけを隠した対照との差。影とデノイズの違いも含む。')
    for size in ('mobile','native'):
        print(size,'mean  |p99.5|   |d|>12   high_rms')
        for mode in ('uniform','weighted'):
            records=[item[mode][size] for item in frames]
            print(mode,*[round(float(np.mean([r[key] for r in records])),3)
                         for key in ('mean','tail','pixels_over_12','high_rms')])
    print('相当開角',[(x['F'],round(x['equivalent_deg'],1))for x in profiles[:14]])
    (dest/'sensitivity.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    assert cv2.imwrite(str(dest/'sensitivity.png'),cv2.cvtColor(np.vstack(panels),cv2.COLOR_RGB2BGR))


if __name__=='__main__':
    proof(sys.argv[1],'--trial' in sys.argv)
