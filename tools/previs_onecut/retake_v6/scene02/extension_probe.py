"""原板の肩帯の自由度を計測。上体は投擲補正の前後で同一。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
from timing import source
from runners import actors,R,D,U
from throw import world

sc=c.bpy.context.scene
arm,staff,arms=actors(sc)[2]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE'):o.hide_viewport=True
out=BASE/sys.argv[-1]
bag=arm.animation_data.action.layers[0].strips[0].channelbag(arm.animation_data.action_slot)
for b in arm.pose.bones:
    if 'Clav' in b.name or 'Neck' in b.name or 'Spine' in b.name or 'Upperarm' in b.name:
        print('BONE',b.name,b.parent.name,b.rotation_mode,b.bone.use_connect,b.bone.length,list(b.scale),[(co.type,co.name)for co in b.constraints])
        for fc in bag.fcurves:
            if b.name in fc.data_path and fc.array_index==0:print('FC',fc.data_path,len(fc.keyframe_points),fc.keyframe_points[0].interpolation)
data=[]
for k in range(-192,193,2):
    t=720+k/32
    sc.frame_set(int(t),subframe=t%1)
    rec={'t':t}
    for name in ('R_Clavicle','R_Upperarm','Spine02','Head'):
        b=arm.pose.bones[name]
        rec[name]=list(world(arm,name))
        rec[name+'_q']=list((arm.matrix_world@b.matrix).to_quaternion())
        rec[name+'_local']=list(b.rotation_quaternion)
    data.append(rec)
c.write(out/'clavicle.json',data)
print('AXIS',list(R),list(D),list(U))
