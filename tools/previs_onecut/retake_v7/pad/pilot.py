"""点火直後の発光を別露光で比較。重さ、散水、着火間隔、圧力を変えず中央の燃焼室だけから先に光を出す。"""
from pathlib import Path
import sys

import cv2
import numpy as np

import expose
from expose import volume,shutter,show,tl,ascent,stock

cv2.setNumThreads(1)
INPUT=show.OUT/'pad/Flight02'
FIRST=show.EVENTS['ignition']-show.HEAD[4]


def transmission(row,more,f):
    # 中央ノズルの排気中でのみ発光量の立ち上がりを速める。
    # 元の3次元輸送は引き続き蒸気、点火順、奥行きと0.5コマの露光を担う。
    old=volume.engine
    integrate=old()
    explored=[]
    h,w=720,1280

    def ray(cam,z,width,height,a,lift,early,*args):
        elapsed=a-shutter.clock.IGNITION
        status=integrate(cam,z,width,height,a,lift,early,*args)
        assert status==0
        rays=args[4]
        assert rays.shape==(h,w,8)
        if 0.<elapsed<10.:
            # 既存の輸送結果のうち、中心室の下流と交差し、既に点火している光路だけを使う。
            # ビームの半径は噴出口から外へわずかに拡大する。
            active=rays[:,:,6]>1.e-7
            j,i=np.nonzero(active)
            direction=cam[3:12].reshape(3,3)
            dx=(i+.5-cam[14])/cam[12]
            dy=(j+.5-cam[15])/cam[13]
            vectors=direction[2]+dx[:,None]*direction[0]+dy[:,None]*direction[1]
            uv=vectors[:,:2]
            distance=-(uv@cam[:2])/np.maximum(.00001,np.sum(uv*uv,axis=1))
            foot=cam[:3]+distance[:,None]*vectors
            radius=np.linalg.norm(foot[:,:2],axis=1)
            focus=np.exp(-((radius/2.05)**4))*np.clip((5.1-foot[:,2])/2.,0.,1.)
            # 中央点火音の直後3コマで火が回る。離れたノズルと床の火花には足さない。
            arc=.194*ascent.smooth(elapsed,0.,2.55)*(1.-ascent.smooth(elapsed,3.,10.))
            signal=rays[j,i,6]
            amount=np.minimum(1.4,signal*arc/max(.0001,early))*focus
            heat=amount.astype('f')[:,None]*np.array([.94,.423,.102],'f')
            rays[j,i,:3]+=heat
            rays[j,i,6]+=amount
            explored.append((elapsed,float(early),float(amount.max(initial=0)),int((amount>.05).sum())))
        return status

    try:
        volume.engine=lambda:ray
        data=expose.develop(INPUT,f,more)
    finally:
        volume.engine=old
    return data,explored


def run(take,frames):
    assert take.startswith('Pilot') and take.isidentifier()
    folder=show.OUT/'changed'/take
    sheet=folder/'plates'
    sheet.mkdir(exist_ok=True,parents=True)
    more=np.load(INPUT/'manifolds.npy',mmap_mode='r')
    rows=[]
    for f in frames:
        assert FIRST<f<=FIRST+10
        g=f+show.HEAD[4]
        old=INPUT/f'prints/{f:04}.png'
        original=tl.read(old.with_suffix('.json'))
        assert original['sha256']==tl.sha(old)
        path=sheet/f'{g:04}.png'
        record=folder/f'log/{g:04}.json'
        if record.exists():
            row=tl.read(record)
            assert tl.sha(path)==row['sha256'] and tl.sha(__file__)==row['recipe']
            assert row['input_sha']==tl.sha(old)
        else:
            source=tl.read(INPUT/f'frames/{f+show.OFFSET:04}.json')
            (plate,value),strength=transmission(source,more,f)
            assert value['camera']==original['camera'] and value['thrust']==original['thrust']
            diff=plate.astype('i2')-tl.get(old).astype('i2')
            assert np.min(diff)>=-1 and np.isfinite(plate).all()
            assert cv2.imwrite(str(path),plate,[cv2.IMWRITE_PNG_COMPRESSION,2])
            row=dict(G=g,F=f,scene=5,raw=old,input_sha=tl.sha(old),take=take,
                     sha256=tl.sha(path),recipe=tl.sha(__file__),strength=strength,mae=float(abs(diff).mean()),
                     peak=int(diff.max()),large=int((diff.max(2)>15).sum()),clip=int((plate.min(2)==255).sum()),
                     shutter=value['subframes'],pressure=value['thrust'],projected=value['camera'])
            tl.dump(record,row)
        rows.append(row)
        print(g,round(row['mae'],3),row['peak'],row['large'],row['clip'],flush=True)
    if [r['F'] for r in rows]==list(range(FIRST+1,FIRST+11)):
        tl.dump(folder/'index.json',rows)


if __name__=='__main__':
    name,spec=sys.argv[1:]
    run(name,range(FIRST+1,FIRST+11) if spec=='all' else list(map(int,spec.split(','))))
