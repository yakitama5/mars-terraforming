"""左股関節は走行の原軌道。地表から計測した足首と足底の向きに膝を解く。"""
from stride import BONES,positions,pose,bake
from alignment import smooth


def plant(sc,arm):
    times=[k/8 for k in range(713*8,724*8+1)]
    limbs=positions(sc,[arm],times)[arm.name]
    planted=limbs[times.index(718.5)][0]
    target,rotation,_=planted['bones'][2]
    controls=[[] for _ in BONES]
    margins=[]
    for f,(leg,_)in zip(times,limbs):
        chain=leg['bones']
        ankle,q,r=chain[2]
        blend=smooth(f,714.5,1.75)*(1-smooth(f,720.125,2.0))
        shift=blend*(target-ankle)
        h,k=[a[0]for a in chain[:2]]
        margins.append((h-k).length+(k-ankle).length-(ankle+shift-h).length)
        new=list(pose(chain,shift)) if blend>0 else [a[2]for a in chain]
        new[2]=new[2]@q.inverted()@q.slerp(rotation,blend)
        for track,value in zip(controls,new):
            value.normalize()
            if track:value.make_compatible(track[-1][1])
            track.append((f,value))
    bag=arm.animation_data.action.layers[0].strips[0].channelbag(arm.animation_data.action_slot).fcurves
    for name,control in zip(BONES,controls):
        path=arm.pose.bones['L_'+name].path_from_id('rotation_quaternion')
        from mathutils import Quaternion
        tracks=[bag.find(path,index=i)for i in range(4)]
        other=[(k.co.x,Quaternion([fc.evaluate(k.co.x)for fc in tracks]))for k in tracks[0].keyframe_points if k.co.x<times[0] or k.co.x>times[-1]]
        combined=sorted(other+control,key=lambda r:r[0])
        for i in range(1,len(combined)):
            if combined[i][1].dot(combined[i-1][1])<0:combined[i][1].negate()
        bake(arm,path,combined)
    return dict(source=[716.25,720.125],target=list(target),room_mm=min(margins)*1000)
