"""固定区間内のワールド座標と姿勢を1/8コマと原画時刻で再検査。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
from runners import actors
from stride import positions
from settle import BASE
from timing import source
import block,numpy as np
sc=c.bpy.context.scene
a,s,b=actors(sc)[2]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE'):o.hide_viewport=True
print('PLANTED',block.plant(sc,a))
times=[k/8 for k in range(716*8,720*8+1)]+[source(k/8)for k in range(684*8,688*8+1)]
rows=positions(sc,[a],times)[a.name]
for f,(left,_) in zip(times,rows):
    if f<716.25:continue
    x=left['toe']
    h,k,w=[b[0]for b in left['bones']]
    if (x-rows[4][0]['toe']).length>.0005:print('DRIFT',round(f,3),round((x-rows[4][0]['toe']).length*1000,3))
for f in (716.375,716.465,716.474,716.48,716.495,716.499,716.5,716.501):
    sc.frame_set(int(f),subframe=f%1)
    k=a.pose.bones['L_Thigh']
    print(f,*(np.array(x).round(4)for x in (k.rotation_quaternion,a.matrix_world@k.head,a.matrix_world@k.tail)))
