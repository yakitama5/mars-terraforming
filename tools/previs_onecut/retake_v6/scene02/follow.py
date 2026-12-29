"""I04c 既存の弾道・走者・カメラを固定し、離手の肩まわりと遊脚への復帰を連続にする。"""
from mathutils import Quaternion,Vector
from throw import action,world
from runners import R,D,U,actors
from stride import BONES,positions,pose,bake
from alignment import smooth
from transition import solution
import numpy as np


def replace(obj,path,samples):
    ad=obj.id_data.animation_data
    curves=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    tracks=[curves.find(obj.path_from_id(path),index=i) for i in range(len(samples[0][1]))]
    init=Quaternion if len(tracks)==4 else Vector
    prior=[(p.co.x,init([fc.evaluate(p.co.x)for fc in tracks])) for p in tracks[0].keyframe_points
           if p.co.x<samples[0][0] or p.co.x>samples[-1][0]]
    result=sorted(prior+samples,key=lambda v:v[0])
    if init==Quaternion:
        for (_,a),(_,b) in zip(result,result[1:]):b.make_compatible(a)
    action(obj,path,result)


def throw_arc(sc,arm,arm_setup):
    socket,chain,guides=arm_setup
    upper,fore,hand=guides
    def components(v):
        return np.array([u.dot(v) for u in (R,D,U)])
    def vector(v):return R*float(v[0])+D*float(v[1])+U*float(v[2])
    top,lower,location=[],[],[]
    for i in range(719*8,723*8+1):
        t=i/8
        sc.frame_set(int(t),subframe=t%1)
        s,e,w=[world(arm,'R_'+j) for j in ('Upperarm','Forearm','Hand')]
        su,sw=solution(t-32,components(e-s),components(w-s))
        a,b=vector(su),vector(sw)
        top.append((t,(e-s).rotation_difference(a)@upper.rotation_quaternion))
        lower.append((t,(w-e).rotation_difference(b-a)@fore.rotation_quaternion))
        location.append((t,hand.location.copy() if t<=720 else s+b))
    replace(upper,'rotation_quaternion',top)
    replace(fore,'rotation_quaternion',lower)
    replace(hand,'location',location)


def recover(sc,arm):
    # 毎1/8コマで脚の実際のボーンを参照。支持期の終端を固定し、後方で蹴り出す間に足先の弧を整える。
    times=[i/8 for i in range(719*8,741*8+1)]
    legs=[v[0] for v in positions(sc,[arm],times)[arm.name]]
    xyz=np.asarray([v['toe'] for v in legs])
    orientations=[v['bones'][2][1].copy() for v in legs]
    for a,b in zip(orientations,orientations[1:]):b.make_compatible(a)
    controls=[[]for _ in BONES]
    for i,t in enumerate(times):
        chain=legs[i]['bones']
        ankle,q,r=chain[2]
        alpha=smooth(t,720.125,1.125)*(1.-smooth(t,738.5,1.50))
        if alpha==0:
            updated=[v[2] for v in chain]
        else:
            w=np.exp(-.5*((np.array(times)-t)/.345)**2)
            w/=w.sum()
            desired=q.slerp(Quaternion(w@np.asarray(orientations)).normalized(),alpha)
            goal=legs[i]['toe'].lerp(Vector(w@xyz),alpha)
            delta=goal-desired@(q.inverted()@(legs[i]['toe']-ankle))-ankle
            updated=list(pose(chain,delta))
            updated[2]=updated[2]@q.inverted()@desired
        for record,value in zip(controls,updated):record.append((t,value.normalized()))
    for name,record in zip(BONES,controls):replace(arm.pose.bones['L_'+name],'rotation_quaternion',record)
    moved=np.array([v[0]['toe']for v in positions(sc,[arm],times)[arm.name]])
    return dict(times=times,before=xyz.tolist(),after=moved.tolist())


def install(sc):
    hidden=[o for o in sc.objects if not o.hide_viewport and o.type in ('MESH','VOLUME','CURVE')]
    for o in hidden:o.hide_viewport=True
    arm,staff,arms=actors(sc)[2]
    try:
        throw_arc(sc,arm,arms['R'])
        return recover(sc,arm)
    finally:
        for o in hidden:o.hide_viewport=False
