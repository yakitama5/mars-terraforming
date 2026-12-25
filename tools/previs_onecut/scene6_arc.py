"""Scene06。旗の背後から地球が出ないよう、カメラの回り込みを引きに先行させる。"""
import bpy,sys,json,math,numpy as np
from mathutils import Vector,Quaternion
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from v4.s02_terrain import smoothstep as smooth
from previs_metrics import coverage,stats
s=bpy.context.scene
cam=s.camera
D=Path(bpy.data.filepath).parent
orig=json.loads((D/'motion_metrics_iter_1.json').read_text())['frames']
rows=[]
actors=s.objects
objects={'flag':[x for x in actors['S06 flag shaft'].parent.children_recursive if x.type=='MESH'],'earth':[actors['Distant Earth']],'head':[x for x in actors['Gold visor'].parent.children_recursive if x.type=='MESH']}
def bend(f):
    s.frame_set(f)
    p=cam.location.copy()
    q=cam.rotation_quaternion.copy()
    if 98<f<156:
        origin=orig[f-1]
        p=Vector(origin['pos'])
        q=Quaternion(origin['quat'])
        view=q@Vector((0,0,-1))
        a=p+view*((.05-p.y)/view.y)
        roll=math.radians(origin['roll'])
        p.x-=.672*smooth(98,135,f)*(1-smooth(135,156,f))
        p.z+=.317*smooth(110,138,f)*(1-smooth(138,156,f))
        a.x-=.071*smooth(106,136,f)*(1-smooth(136,156,f))
        a.z-=.023*smooth(120,138,f)*(1-smooth(138,156,f))
        new=(a-p).to_track_quat('-Z','Y')@Quaternion((0,0,1),roll)
        new.make_compatible(q)
        cam.rotation_quaternion=new
        cam.location=p
        cam.keyframe_insert('rotation_quaternion',frame=f)
        cam.keyframe_insert('location',frame=f)
        s.frame_set(f)
for f in range(99,156):bend(f)
for f in range(1,193):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    mat=cam.matrix_world.copy()
    inv=mat.inverted()
    sub={k:coverage(v,dg,inv,cam.data) for k,v in objects.items()}
    earth=sub['earth'].get('bounds')
    row=dict(frame=f,pos=list(mat.translation),quat=list(cam.rotation_quaternion),roll=math.degrees(math.atan2(mat[2][0],mat[2][1])),subjects=sub)
    if earth and f>=120:
        row['flag_gap']=(sub['flag']['bounds'][0][0]-earth[1][0])*854
        row['head_gap']=(sub['head']['bounds'][0][1]-earth[1][1])*480
        row['visibility']=min(1.,max(0.,earth[1][1]/(earth[1][1]-earth[0][1])))
    rows.append(row)
flags=stats(rows,24)
for r in rows[98:156]:
 if r['frame']%4==0 or 131<=r['frame']<=149:print(r['frame'],*[round(r.get(k,-1),3) for k in ['speed','angular_speed','angular_acceleration','flag_gap','head_gap','visibility']],*[round(x,3) for x in r['pos']])
print('flags',flags,'peak',max((r['angular_speed'],r['frame']) for r in rows))
seen=[r for r in rows if r.get('visibility',0)>0]
print('VISIBLE',seen[0]['frame'],min((r['flag_gap'],r['frame']) for r in seen),min((r['head_gap'],r['frame']) for r in seen))
if '--save' in sys.argv:
 assert min(r['flag_gap'] for r in seen)>8 and min(r['head_gap'] for r in seen)>4
 assert np.all(np.diff([r.get('visibility',0.) for r in rows])>=-1e-6)
 (D/'arc2.json').write_text(json.dumps(rows,indent=2))
 bpy.context.preferences.filepaths.save_version=0
 s.frame_set(1)
 bpy.ops.wm.save_as_mainfile(filepath=str(D/'motion_iter_2.blend'),compress=True)
