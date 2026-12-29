"""出演中の頭部正面と足場の再評価。眼球の注視や接触面積は推定しない。"""
import sys, bpy, json, math, fcntl
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'v3'),str(HERE.parents[1])]
from mammoth import *
from render import digest,metal
import grip,stride


def sample(sc,take):
    metal(sc)
    read=lambda p:json.loads(p.read_text())
    assert digest(Path(bpy.data.filepath))==read(take/'settings.json')['source']
    people=list(grip.actors(sc))
    skins={skin for arm,_,skin,_ in people}
    for o in sc.objects:
        if o.type in ('MESH','VOLUME','CURVE') and o not in skins:o.hide_viewport=True
    graph=bpy.context.evaluated_depsgraph_get()
    poses={r['frame']:r for r in read(take/'camera.json')['rows']}
    rows=[]
    for f in range(560,757):
        sc.frame_set(f)
        ref=poses[f]
        prey=Vector(ref['animal']['tripo::Head_1']['p'])
        item=dict(frame=f)
        for name,(arm,staff,skin,wood) in zip('ABC',people):
            b=arm.pose.bones['Head']
            p=arm.matrix_world@b.head
            delta=(p-Vector(ref[name]['points']['Head'])).length
            assert delta<1.e-4,(f,name,delta)
            # v3/run_cycle.py の走者ローカル正面 +X を静止時の頭骨から姿勢変換。
            q=arm.matrix_world.to_quaternion()@b.matrix.to_quaternion()@b.bone.matrix_local.to_quaternion().inverted()
            direction=q@Vector((1,0,0))
            target=(prey-p).normalized()
            yaw=lambda v:math.degrees(math.atan2(v.dot(R),v.dot(D)))
            pitch=lambda v:math.degrees(math.asin(max(-1,min(1,v.z))))
            hit=arm['plant_contacts']
            j=min(range(len(hit)),key=lambda n:abs(hit[n]-f))
            side=stride.SIDES[(j+int(arm['first_right']))%2]
            marker=stride.marker(arm,side)
            obj=skin.evaluated_get(graph)
            m=np.array(obj.matrix_world)
            v=np.empty((len(obj.data.vertices),3),'f')
            obj.data.vertices.foreach_get('co',v.ravel())
            z=v@m[2,:3]+m[2,3]
            idx=np.flatnonzero(z<z.min()+.004)
            low=(v[idx]@m[:3,:3].T+m[:3,3])
            floor=min(ground(x)for x in low)
            item[name]=dict(head_reference_gap_m=delta,front=list(direction),toward=list(target),
                yaw_deg=yaw(direction),pitch_deg=pitch(direction),target_yaw_deg=yaw(target),target_pitch_deg=pitch(target),
                target_gap_deg=math.degrees(direction.angle(target)),support_f=hit[j],foot=side,toe=list(marker),
                target_age_f=f-hit[j],sole_clearance_m=floor,hidden=skin.hide_render)
        rows.append(item)
        if f%30==0:print('ACTORS',f,flush=True)
    save(take/'qa/actors.json',dict(description='頭部基準は腕リグの静止正面+X。足裏は変形後メッシュで最下点から高さ4mm内の頂点。足場を含む1コマ刻みの追跡。',rows=rows))


if __name__=='__main__':
    take=OUT/sys.argv[sys.argv.index('--')+1]
    with (OUT.parent/'render.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        sample(bpy.context.scene,take)
