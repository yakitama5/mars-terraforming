"""原板の遊脚の補間を選定するための計測。"""
import sys,pathlib,ctypes
sys.dont_write_bytecode=True
ctypes.CDLL(None).pthread_set_qos_class_self_np(0x09,0)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_measure import *
arm=next(actors(sc))[0]
old=arm.animation_data.action
def curves():
    ad=arm.animation_data
    path=arm.pose.bones['R_Thigh'].path_from_id('rotation_quaternion')
    bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    return [bag.find(path,index=i) for i in range(4)]
def test():
    tracks=curves()
    q=np.array([[fc.evaluate(t) for fc in tracks] for t in np.linspace(681.75,682,2049)])
    n=q/np.linalg.norm(q,axis=1,keepdims=True)
    target=np.linspace(n[0],n[-1],len(n))
    target/=np.linalg.norm(target,axis=1,keepdims=True)
    print('max difference',np.max(np.linalg.norm(n-target,axis=1)),np.max(np.linalg.norm(np.diff(n,axis=0),axis=1)),flush=True)
test()
mane.thigh(arm)
for fc in curves():
    a,b=[p for p in fc.keyframe_points if 681.75<=p.co.x<=682]
    print(fc.array_index,a.handle_right_type,a.handle_left_type,b.handle_right_type,b.handle_left_type,tuple(a.handle_right),tuple(b.handle_left))
test()
for eps in (1/2048,1/256,1/64):
    ad=arm.animation_data
    ad.action=old.copy()
    tracks=curves()
    u,v=np.array([[fc.evaluate(t) for fc in tracks] for t in (681.75,682.)])
    for i,fc in enumerate(tracks):
        count=len(fc.keyframe_points)
        fc.keyframe_points.add(2)
        for k,time,size in [(-2,681.75+eps,u),(-1,682-eps,v)]:
            point=fc.keyframe_points[k]
            point.co=(time,size[i]/np.linalg.norm(size))
            point.interpolation='LINEAR'
        fc.update()
    print(eps,len(fc.keyframe_points)-count,flush=True)
    test()
