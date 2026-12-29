"""V6の風、足跡、支持・振動を維持しながら穂と稜線の奥行きにごく小さな寄りをつける。"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
sys.dont_write_bytecode=True
sys.path[:0]=[str(BASE/'retake_v6/scene02'),str(HERE)]
import plate as prior
import tremor
sys.path.insert(0,str(BASE/'retake_v6/breeze22'))
import breeze
import strata
import tilt

c=prior.c


def drift(camera,controls,reference):
    # ロールを作らない見上げと、動物の接地から届く鉛直振動は別工程。
    pan=tilt.replay(reference['rows'])
    route={round(t*8):(q,lens) for t,*q,lens in pan['curve']}
    tracks=[controls[f'rotation_quaternion[{i}]']for i in range(4)]
    focus=controls['lens[0]']
    keys=[{round(p.co.x*8):p for p in c.keyframe_points if 388.75<=p.co.x<=556.5}
          for c in [*tracks,focus]]
    samples=[]
    for k in range(389*8,int(tilt.STOP*8)+1):
        t=k/8.
        key=keys[4][k]
        assert key.interpolation=='LINEAR'
        old=key.co.y
        if tilt.START<t<tilt.STOP:
            q,mm=route[k]
            for poses,value in zip(keys[:4],q):
                assert poses[k].interpolation=='LINEAR'
                poses[k].co.y=value
        else:
            mm=old*tilt.press(t) if t<=tilt.START else old
        key.co.y=mm
        samples.append((t,old,key.co.y))
    for track in [*tracks,focus]:
        track.update()
    camera.data.animation_data.action.update_tag()
    curve=np.array(samples)
    rate=np.diff(curve[:,2])*8
    assert curve[0,1]==curve[0,2] and curve[-1,1]==curve[-1,2]
    assert .010<max(rate[:1024])<.04 and abs((curve[1,2]-curve[0,2])-(curve[1,1]-curve[0,1]))<1.e-5
    assert min(rate)>-1.10
    return dict(keys=samples,peak=max(rate[:1024]),min_rate=min(rate),tilt=pan)


class ProjectionReady(Exception):
    pass


def expose(folder,spec):
    sc=bpy.context.scene
    dry=spec=='layout'
    if dry:
        # カメラ設計だけを確認する。撮影設定やデバイスには一切触れず作業を終了する。
        c.metal=lambda sc:None
    else:
        import os
        assert Path(os.environ['MARS_SERIAL_LOCK'])==BASE/'assets/v6_retake_assets/cycles.lock'
    changes=strata.build(sc)
    wind=breeze.rephase(sc)
    save=c.write
    status=folder/'press.json'
    config=dict(mountains=changes,wind=wind,mode='layout' if dry else 'final',
                code={k:c.digest(HERE/k) for k in ('strata.py','reeds.py','tilt.py')},
                breeze=c.digest(Path(breeze.__file__)))
    if status.exists():
        assert c.read(status)==json.loads(json.dumps(config))
    save(status,config)
    active=[]

    def record(path,obj):
        if path==folder/'trajectory.json':
            save(folder/'tripod.json',obj)
            rig=c.camera_c1.controls(sc.camera)
            ride=drift(sc.camera,rig,obj)
            save(folder/'travel.json',ride)
            step=breeze.vibration(sc.camera,rig,tremor.STEPS)
            save(folder/'footfall.json',step)
            for row in obj['rows']:
                t=row['source']
                row['quaternion']=[rig[f'rotation_quaternion[{i}]'].evaluate(t) for i in range(4)]
                row['lens']=rig['lens[0]'].evaluate(t)
            active.append(True)
            print('STEP FOCUS',step['count'],ride['peak'],changes['outcrops'],flush=True)
        save(path,obj)
        if dry and path==folder/'trajectory.json':
            raise ProjectionReady

    c.write=record
    try:
        prior.main(folder,'371' if dry else spec,'final','1234')
    except ProjectionReady:
        assert dry
        print('VERIFIED CAMERA ONLY',flush=True)
    assert active==[True]


if __name__=='__main__':
    target,selection=sys.argv[sys.argv.index('--')+1:][:2]
    expose(Path(target),selection)
