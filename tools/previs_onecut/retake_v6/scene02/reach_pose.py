import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
import grip,math
sc=c.bpy.context.scene
a,s,b,w=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE'):o.hide_viewport=True
for n in range(624,656):
    t=c.source(n)
    sc.frame_set(int(t),subframe=t%1)
    arm,fore=[a.pose.bones['R_'+j]for j in ('Upperarm','Forearm')]
    q=arm.matrix.to_quaternion().rotation_difference(fore.matrix.to_quaternion())
    print(n,round(math.degrees(q.angle),1),round(math.degrees(arm.vector.angle(fore.vector)),1))
