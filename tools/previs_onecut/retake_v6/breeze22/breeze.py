"""草の旧時計を復元。草の風と三脚に伝わる衝撃を異なる経路で駆動する。"""
from math import sin,cos,pi,atan,exp
import numpy as np


def ease(t):
    x=min(1.,max(0.,t))
    return x**3*(10.-15.*x+6.*x*x)


def clock(t):
    # 古い22コマのずれを前後の3秒に配る。時計を戻したり1コマ飛ばしたりしない。
    return t+22.*ease((t-440.)/80.)


def phase(t,j):
    phi=j*pi/2
    return .7*sin(t*.104+phi)+.24*cos(t*.23-phi)


def repair(fc,j):
    path=fc.data_path
    keys=fc.keyframe_points
    anchor=[(float(k.co.x),float(k.co.y))for k in keys if 468<=k.co.x<=498]
    verify=lambda f:phase(f if f%4==0 else f+22.,j)
    assert len(anchor)>9 and max(abs(v-verify(f)) for f,v in anchor)<.00001,(path,anchor)
    grid=np.arange(390*8,559*8+1,dtype='d')/8.
    original=np.array([fc.evaluate(float(t))for t in grid])
    # 既存の曲線の値・接線を動かさないよう区間外のハンドルを固定。
    # 436〜526のうち両端は、従来の曲線にそのまま戻す。
    keep=[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation)
        for k in keys if k.co.x<=436 or k.co.x>=526]
    samples=[]
    for i in range(436*8+1,526*8):
        t=i/8.
        q=ease((t-438.)/10.)*ease((524.-t)/10.)
        y=fc.evaluate(t)*(1.-q)+q*phase(clock(t),j)
        samples.append(((t,y),(t,y),(t,y),'LINEAR'))
    table=sorted(keep+samples,key=lambda p:p[0][0])
    keys.clear()
    keys.add(len(table))
    for k,(xy,l,r,mode) in zip(keys,table):
        k.interpolation='LINEAR' if xy[0]==436 else mode
        k.handle_left_type='FREE'
        k.handle_right_type='FREE'
        k.co=xy
        k.handle_left=l
        k.handle_right=r
    fc.update()
    values=np.array([fc.evaluate(float(t))for t in grid])
    outside=(grid<=436)|(grid>=526)
    assert np.max(abs(values[outside]-original[outside]))<1.e-6
    speed=np.abs(np.diff(values)*8.)
    hot=(grid[:-1]>=436)&(grid[:-1]<=526)
    peak=float(speed[hot].max())
    assert peak<.232,(path,peak)
    assert np.max(abs(values))<=1.
    bad=(grid>=468)&(grid<=498)
    return dict(path=path,previous=anchor,
        first=390,eighth_frames=len(values),original=original.tolist(),values=values.tolist(),
        peak_rate=peak,former_peak_rate=float(np.max(abs(np.diff(original[bad])))*8.),
        outside_error=float(np.max(abs(values[outside]-original[outside]))))


def rephase(sc):
    result={}
    for k in range(4):
        obj=sc.objects[f'Steppe {k}']
        data=obj.data.shape_keys
        anim=data.animation_data
        bag=anim.action.layers[0].strips[0].channelbag(anim.action_slot)
        wind=[]
        for j in range(2):
            block=data.key_blocks[f'Wind {j}']
            fc=bag.fcurves.find(block.path_from_id('value'))
            wind.append(repair(fc,j))
        data.update_tag()
        result[obj.name]=wind
    assert all(r==result['Steppe 0']for r in result.values())
    return result


def shake(frame,events):
    # 接触でカメラ台が沈み、その短い反動で全画面が揺れる。24.6mm・720pでの目標振幅。
    amplitude=(.86,1.52,2.65,4.32,7.18,13.25)
    def impulse(t):
        if t<=0 or t>=15:return 0.
        ring=.82*cos(1.43*(t-1))+.18*cos(1.99*(t-1))
        return -ease(t/.93)*(1-ease((t-9)/6))*exp(-.227*(t-1))*ring
    return sum(r*impulse(frame-event) for event,r in zip(events,amplitude))


def vibration(cam,controls,events):
    from mathutils import Quaternion
    curves=[controls[f'rotation_quaternion[{k}]']for k in range(4)]
    lens=controls['lens[0]']
    keys=[{round(p.co.x*8):p for p in fc.keyframe_points if 390<=p.co.x<=557}for fc in curves]
    angles={}
    history=[]
    for tick in range(390*8,557*8+1):
        frame=tick/8.
        dy=shake(frame,events)
        orig=[fc.evaluate(frame) for fc in curves]
        focal=lens.evaluate(frame)*1280/cam.data.sensor_width
        theta=atan(dy/focal)
        if dy:
            assert all(tick in channel and channel[tick].interpolation=='LINEAR' for channel in keys),frame
            q=Quaternion(orig) @ Quaternion((1,0,0),theta)
            angles[tick]=list(q)
        history.append([frame,dy,theta,*orig])
    for tick,rot in angles.items():
        for channel,v in zip(keys,rot):channel[tick].co.y=v
    for fc in curves:fc.update()
    for rec in history:
        f,dy,theta,*orig=rec
        rot=[fc.evaluate(f)for fc in curves]
        expected=angles.get(round(f*8),orig)
        assert np.max(np.abs(np.subtract(expected,rot)))<1.e-6,(f,rot,expected)
        rec.extend(rot)
    return dict(fields=['F','offset_y_720','pitch_rad','w','x','y','z','new_w','new_x','new_y','new_z'],
                events=events,count=len(angles),rows=history)
