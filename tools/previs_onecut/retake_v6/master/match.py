"""同一画角、同一時刻と実イベント合わせを区別し、比較する2枚を記録する。"""
from pathlib import Path
import sys
import math
import numpy as np
import cv2
from timeline import *
from finder import contact
import nanokit
nanokit.enable()
import lensfilm,proofs

SATURN=BASE/'assets/v4_retake_assets/scene05'

def signed(path):
    info=read(path.with_suffix('.json'))
    assert sha(path)==info['sha256']
    return info

def signature(a):
    f=a.astype('f')
    grey=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
    return dict(mean=float(grey.mean()),percentile=np.percentile(grey,[1,10,50,90,99,99.9]).tolist(),
        clipping_rgb=int(np.sum(np.all(f>254,axis=2))),dark=int(np.sum(grey<2)),
        micro_rms=float((grey-cv2.GaussianBlur(grey,(0,0),1.4)).std()))

def card(folder,pairs,width=460):
    dest=folder/'qa'
    dest.mkdir(exist_ok=True)
    summary=[]
    display=[]
    for idx,(label,a,b) in enumerate(pairs,1):
        row=dict(title=label,source=[a,b],sha=[sha(a),sha(b)])
        A,B=map(get,(a,b))
        assert A.shape==B.shape,(a,b)
        h,w=A.shape[:2]
        row['resolution']=[w,h]
        row['image']=[signature(A),signature(B)]
        row['measure']=lensfilm.compare(A[:,:,::-1],B[:,:,::-1])
        if 'same' in label or 'material' in label:
            row['mean_abs_difference']=float(abs(A.astype('f')-B).mean())
        fn=dest/f'pair{idx:02}.png'
        assert cv2.imwrite(str(fn),np.hstack([A,B]))
        display.extend([(f'{idx:02}  {who} {path.stem}  |  {label}',path)for who,path in [('A',a),('B',b)]])
        summary.append(row)
    for part,i in enumerate(range(0,len(display),10)):
        contact(dest/f'board{part+1:02}.jpg',display[i:i+10],2,width)
    dump(dest/'pairs.json',summary)
    print('VERIFIED',folder.name,len(summary),flush=True)


def launch(name,plan):
    folder=OUT/'scene05'/name
    other=SATURN/('preview02'if name.startswith('preview')else 'final01')
    rows=[]
    summary=[]
    source=sha(folder/'negative.json')
    for a,b,label in plan:
        A,B=[p/'frames'/f'{k:04}.png'for p,k in [(other,a),(folder,b)]]
        r,t=signed(A),signed(B)
        if b<=134 or b==747:
            from continuity import datum,align
            pose=t['camera']if b<=134 else align(t['camera'],datum(folder))
            for key in ('camera_world','position_m','shift','lens_mm','focus_m','exposure_ev'):
                assert np.max(np.abs(np.subtract(r['camera'][key],pose[key])))<.0001,(b,key)
        assert t['source']==source
        d=float(t['vfx']['evaluated'][2]-ascent.height(b))
        assert abs(d)<.0001
        summary.append(dict(f5=a,f6=b,action=label,y5=r['vfx']['height'],y6=t['vfx']['height'],
            y_err_mm=d*1000,samples=[r['samples'],t['samples']],lens=[r['camera']['lens_mm'],t['camera']['lens_mm']],
            seconds=[r['seconds'],t['seconds']],hot=t['vfx']['radiance'],steam=t['vfx']['quench']))
        rows.append((label,A,B))
    card(folder,rows)
    dump(folder/'qa/events.json',summary)


def moon(name,frames):
    folder=OUT/'scene06'/name
    pairs=[]
    summary=[]
    for f in frames:
        old=prior()[OLD[5]+f-1]
        A,B=BASE/old['input'],folder/'frames'/f'{f:04}.png'
        r,t=signed(A),signed(B)
        assert t['identity']==sha(folder/'camera.json') and r['samples']==t['samples']
        for key in ('camera_world','position_m','focus_m','shift','lens_mm','exposure_ev'):
            assert np.max(np.abs(np.subtract(r['camera'][key],t['camera'][key])))<.00001,(f,key)
        rec=dict(frame=f,pressure=t['body']['press'],dust=t['body']['dust']['count'],spp=t['samples'])
        if f<=94:
            crop=np.s_[536:688,111:426]
            a,b=get(A)[crop],get(B)[crop]
            rec.update(patch=[signature(a),signature(b)],crop=[111,536,426,688])
        summary.append(rec)
        pairs.append(('same camera',A,B))
    card(folder,pairs)
    dump(folder/'qa/events.json',summary)

def timing(name):
    folder=OUT/'scene05'/name
    keys=read(folder/'keys.json')
    d={k:np.asarray(vals)[7::8,1]for k,vals in keys.items()}
    q=np.stack([d[f'rotation_quaternion[{i}]']for i in range(4)],axis=-1)
    q/=np.linalg.norm(q,axis=1)[:,None]
    degrees=np.degrees(2*np.arccos(np.clip(abs((q[1:]*q[:-1]).sum(1)),0.,1.)))
    left=134-17
    right=747-17
    assert np.all(degrees[left:right]<1.0)
    rise=np.degrees(np.arcsin(np.clip(2.*(q[:,1]**2+q[:,2]**2)-1.,-1.,1.)))
    # 光軸の仰角は天頂を越えて折り返す。折返しのない2軸の動きはクォータニオンの差で併記。
    pos=np.stack([d[f'location[{i}]']for i in range(3)],axis=-1)
    speed=np.linalg.norm(np.diff(pos,axis=0),axis=1)*FPS
    state=dict(from_frame=134,to_frame=747,angular_max_deg_frame=float(degrees[left:right].max()),
               angular_peak=int(np.argmax(degrees[left:right]))+134,min_forward_m_s=float(speed[left:right].min()),
               columns=['F','pitch_to_horizon_deg','lens_mm','m_s','degree_per_frame','dof_m','exposure_ev'],rows=[])
    for f in range(134,748):
        j=f-17
        state['rows'].append([f,rise[j],d['lens[0]'][j],speed[j],degrees[j],d['dof.focus_distance[0]'][j],d['ev'][j]])
    dump(folder/'qa/camera.json',state)
    print('VERIFIED angular',state['angular_max_deg_frame'],state['angular_peak'],flush=True)

if __name__=='__main__':
    kind,name,*values=sys.argv[1:]
    if kind=='clock':timing(name)
    elif kind=='lunar':moon(name,[int(f)for f in values])
    elif kind=='launch':
        plan=[]
        for entry in values:
            a,b,label=entry.split(':')
            plan.append((int(a),int(b),label.replace('_',' ')))
        launch(name,plan)
    else:raise ValueError(kind)
