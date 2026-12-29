"""±16fの境界と全時刻を実際の撮影カメラで評価する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rail03 import *

def survey(sc,take):
    field,grain,patch=mount(sc)
    save(take/'controls.json',patch)
    people=list(grip.actors(sc))
    for o in sc.objects:
        if o.type in ('VOLUME','MESH','CURVE','CURVES'):o.hide_viewport=True
    rows=[]
    for tick in range(-16*8,(N+16)*8+1):
        f=tick/8
        row=frame(sc,f)
        az,el=-63.,12.8-5.2*curve(f,148,127)
        moon=H+axis(az,el)*9800
        row['moon_px']=projected(row,moon).tolist()
        row['diameter_px']=1280*row['lens_mm']/36*.0962/math.sqrt(1-.0481**2)
        look=-np.array(row['camera_world'])[:3,2]
        row['horizon_y']=360+1280*row['lens_mm']/36*look[2]/math.hypot(*look[:2])
        row['angles']=[math.degrees(math.atan2(look[0],look[1])),math.degrees(math.asin(look[2]))]
        row['anchor']=projected(row,H+DESTINATION*47.-U*10.4 if f>=120 else Vector((6,37,-24))).tolist()
        if f<=120:
            actors={}
            for name,(a,staff,*_) in zip('ABC',people):
                xyz={s:stride.marker(a,s)for s in stride.SIDES}
                xyz.update(head=a.matrix_world@a.pose.bones['Head'].head,
                      tip=staff.matrix_world@Vector((staff['extent'][1],0,0)),butt=staff.matrix_world@Vector((staff['extent'][0],0,0)))
                actors[name]={k:projected(row,v).tolist()for k,v in xyz.items()}
            a=sc.objects['Armature']
            actors['prey']={s:projected(row,a.matrix_world@a.pose.bones[s].head).tolist()for s in ['tripo::Head_1','tripo::Spine_4','bone_18']+[x+'3'for x in LEGS]}
            row['cast']=actors
        if tick%240==0:print('PROGRESS',f,row['moon_px'],row['horizon_y'],flush=True)
        rows.append(row)
    out={str(j):camera_trace.measure([r for r in rows if abs(r['frame']-j)<=16],j)for j in (0,N)}
    camera_trace.measure(rows,N)
    save(take/'trace.json',dict(rows=rows,edges=out,patch=patch['sha256']))
    print('VERIFIED TRACE',len(rows),flush=True)

if __name__=='__main__':survey(bpy.context.scene,Path(sys.argv[sys.argv.index('--')+1]))
