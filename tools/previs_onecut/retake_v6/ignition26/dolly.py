"""1/8コマ毎の実カメラ制御。1コマ毎に選んだ静止画の間引きは行わない。"""
import numpy as np
from mathutils import Quaternion
from ignition26.countdown import SHIFT,camera,trackclock
from retime import curves
import optics,orbit05

def umbilicals(shot):
    """旋回に写る3本の補給腕は元のF49～132で退避。押さえ金具の時計は移さない。"""
    proof=[]
    sample=np.arange(48*8,135*8+1)/8
    for h in (88.,63.,36.):
        o=shot.sc.objects[f'Swing arm {h}']
        action=o.animation_data.action
        errors=[]
        for fc in curves(action):
            if fc.data_path not in ('location','rotation_euler'):continue
            original=np.array([fc.evaluate(k)for k in sample])
            for k in fc.keyframe_points:
                k.co.x+=SHIFT
            fc.update()
            result=np.array([fc.evaluate(k+SHIFT)for k in sample])
            errors.append(float(np.max(abs(original-result))))
        assert errors and max(errors)<.0001,(h,errors)
        action.update_tag()
        proof.append(dict(name=o.name,channels=len(errors),samples=len(sample),max_error=max(errors)))
    return proof

def build(shot):
    keys=orbit05.c1.controls(shot.cam)
    exposure,=[fc for fc in curves(shot.sc.animation_data.action)if fc.data_path=='view_settings.exposure']
    control=dict(keys,ev=exposure)
    path,_=orbit05.approach()
    records={k:[] for k in control}
    # 測定した始点と終点の外側のハンドルは一切変えない。
    # 供給する区間はF51以降。手前は露光と検査のため2コマ分広く焼く。
    lo,hi=49+SHIFT,trackclock.END+SHIFT
    mark=lambda t:Quaternion([keys[f'rotation_quaternion[{i}]'].evaluate(t) for i in range(4)])
    prev=None
    omega=[]
    for tick in range(lo*8,hi*8+1):
        f=tick/8
        a=f-SHIFT
        t=camera(a)
        p,q,lens,focus,stop,ev=optics.pose(t,path)
        if q.dot(prev if prev is not None else mark(f))<0:q.negate()
        if prev is not None:
            diff=prev.rotation_difference(q).angle
            assert abs(diff)<.05,(f,diff)
            omega.append(diff)
        prev=q.copy()
        for key,y in [('location',p),('rotation_quaternion',q),('lens',[lens]),
                      ('dof.focus_distance',[focus]),('dof.aperture_fstop',[stop]),('clip_start',[.035])]:
            for i,v in enumerate(y):records[f'{key}[{i}]'].append([f,v])
        records['ev'].append([f,ev])
    assert prev.dot(mark(hi))>.99999
    dev={}
    for k,fc in control.items():
        points=fc.keyframe_points
        data=np.empty((len(points),2),dtype='f')
        points.foreach_get('co',data.ravel())
        use=(data[:,0]>=lo)&(data[:,0]<=hi)
        update=np.array(records[k],dtype='f')
        assert np.array_equal(data[use,0],update[:,0])
        assert abs(float(data[use,1][-1]-update[-1,1]))<1.e-4,k
        # ハンドルとベジエ点には触れない。
        for j,(_,val) in zip(np.flatnonzero(use),update):
            p=points[int(j)]
            assert p.interpolation=='LINEAR'
            p.co.y=val
        fc.update()
        dev[k]=max(abs(fc.evaluate(t)-y) for t,y in records[k])
        assert dev[k]<.0001,(k,dev[k])
    for obj in (shot.sc,shot.cam,shot.cam.data):obj.animation_data.action.update_tag()
    return dict(controls=records,peak_angular_deg_s=float(240*np.degrees(max(omega))),interpolation_error=dev,
                start=lo,end=hi,shift=SHIFT,umbilicals=umbilicals(shot))
