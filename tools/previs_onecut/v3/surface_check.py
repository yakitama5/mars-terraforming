"""別プロセスで人物の皮膚、柄の断面、象牙の表面を測り、骨の記録と突き合わせる。"""
from math import atan2,degrees
from pathlib import Path
import json
import sys
import numpy as np
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import hunt
import huntqa
import grip
from column import TRAVEL,CROSS


def transform(points,mat):
    m=np.asarray(mat,dtype=float)
    return points@m[:3,:3].T+m[:3,3]


def fit(a,b):
    # 休止時と評価後の対応頂点群から最小二乗剛体変換を復元。
    x=a.mean(0)
    y=b.mean(0)
    u,s,v=np.linalg.svd((b-y).T@(a-x))
    if np.linalg.det(u@v)<0:
        u[:,-1]*=-1
    q=u@v
    return q,y-q@x


def project(delta,front,left):
    return degrees(atan2(-delta@front,delta@left))


class Surface:
    def __init__(self,obj):
        self.obj=obj
        self.points=np.empty((len(obj.data.vertices),3),'f')
        self.tri=grip.faces(obj)
        obj.data.vertices.foreach_get('co',self.points.ravel())
        self.rest=self.points.copy().astype(float)

    def world(self,graph):
        mesh=self.obj.evaluated_get(graph)
        mesh.data.vertices.foreach_get('co',self.points.ravel())
        return transform(self.points,mesh.matrix_world)


class Runner:
    def __init__(self,arm,staff,body,wood):
        self.arm=arm
        self.staff=staff
        self.mesh=Surface(body)
        self.prop=Surface(wood)
        self.shaft=grip.xyz(wood,staff)
        self.section=[]
        for d in (-.85,.43):
            ids=np.flatnonzero(np.abs(self.shaft[:,0]-d)<.014)
            if len(ids)<40:
                raise ValueError('柄の断面の点数不足')
            self.section.append(ids)
        names=('Head','Pelvis','Spine02')
        groups={body.vertex_groups[k].index:k for k in names}
        available={k:[] for k in names}
        for v in body.data.vertices:
            for g in v.groups:
                if g.group in groups and g.weight>.30:
                    available[groups[g.group]].append((g.weight,v.index))
        rel=body.matrix_world.inverted()@arm.matrix_world
        scale=np.median(np.asarray(body.matrix_world.to_scale()))
        self.targets={}
        self.lateral=np.array(rel.to_3x3()@Vector((0,1,0)))
        for k,pairs in available.items():
            # 骨盤・胸郭そのものの表面を使う。太腿と上腕の末端からの外挿は
            # 上下肢の速い振りを肩と腰の回旋に混入させる。
            ids=np.array([i for w,i in sorted(pairs,reverse=True)[:1600]])
            if len(ids)<20:
                raise ValueError((k,'測定用の皮膚が不足',len(ids)))
            joint=np.array(rel@arm.data.bones[k].head_local)
            self.targets[k]=ids,scale*(self.mesh.rest[ids]-joint)

    def evaluate(self,graph,animal):
        surface=self.mesh.world(graph)
        prop=self.prop.world(graph)
        fit_data={k:fit(rest,surface[ids]) for k,(ids,rest) in self.targets.items()}
        markers={k:t for k,(q,t) in fit_data.items()}
        z=huntqa.ground(markers['Pelvis'])
        a,b=(prop[ids].mean(axis=0) for ids in self.section)
        dx=b-a
        p=markers['Pelvis']
        head=markers['Head']
        # 照合用の各手の支点は柄断面の中点から推定。
        axis=dx/np.linalg.norm(dx)
        x=np.mean(self.shaft[self.section[0],0])
        # 3人はそれぞれ異なる軌道で走る。旋回で生じる共通の方位変化を
        # 体幹の回旋に加えないよう、各時刻に走路基準の座標へ変換する。
        direction=self.arm.matrix_world.to_quaternion()@Vector((1,0,0))
        direction.z=0.
        front=np.array(direction.normalized())
        left=np.cross([0,0,1],front)
        return dict(hip_cm=z*100,head_cm=(head[2]-p[2]+z)*100,
            pelvis_deg=project(fit_data['Pelvis'][0]@self.lateral,front,left),
            shoulder_deg=project(fit_data['Spine02'][0]@self.lateral,front,left),
            grip_cm={s:float((a+axis*(offset-x)-p)@front)*100 for s,offset in self.staff['holds'].items()},
            pitch_deg=degrees(atan2(axis[2],np.linalg.norm(axis[:2]))),
            tip=prop[np.argmax(self.shaft[:,0])].tolist(),
            hits=huntqa.overlap((prop,self.prop.tri),animal))


def inspect(sc,folder,*,continuation=None):
    if continuation is None:
        hunt.optimize(sc)
        hunt.retime(sc)
        hunt.lens_path(sc)
        hunt.gait(sc)
        grip.fit(sc,692)
        hunt.pelt(sc)
    runners=[Runner(*data) for data in grip.actors(sc)]
    from wrist_skin import Wrist
    patch=Wrist(runners[2])
    skin=sc.objects['Mammoth • weighted guard hairs'].parent
    animal=Surface(skin)
    arm=sc.objects['Armature']
    frame=json.loads(arm['column_axes'])
    local=np.array([frame['forward'],frame['lateral'],[0.,0.,1.]])
    world=np.array([TRAVEL,CROSS,[0.,0.,1.]])
    x,y,z=(animal.rest@local.T).T
    ids=np.flatnonzero((x>.435)&(abs(y-.032)>.060))
    for o in sc.objects:
        if o.type in ('MESH','VOLUME'):
            o.hide_viewport=o!=skin and all(o not in (r.mesh.obj,r.prop.obj) for r in runners)
    graph=bpy.context.evaluated_depsgraph_get()
    rows=[]
    start=None
    wrists=[]
    first,last=(continuation[0]*8-2,continuation[1]*8+2) if continuation else (4942,5746)
    for step in range(first,last+1):
        f=step/8
        sc.frame_set(int(f),subframe=f%1.)
        row=dict(frame=f,**patch.measure(graph))
        for i,actor in enumerate(runners[:2]):
            points=grip.xyz(actor.mesh.obj.evaluated_get(graph),actor.staff)
            row['shaft_'+'AB'[i]]=huntqa.overlap((actor.shaft,actor.prop.tri),(points,actor.mesh.tri))
        wrists.append(row)
        if step<5118:
            continue
        body=animal.world(graph)
        people=[r.evaluate(graph,(body,animal.tri)) for r in runners]
        if start is None:
            start=body[ids]
        q,t=fit(start,body[ids])
        residual=np.linalg.norm(start@q.T+t-body[ids],axis=1)
        rel=world@q@world.T
        yaw=degrees(atan2(rel[1,0],rel[0,0]))
        pitch=degrees(atan2(rel[2,0],np.linalg.norm(rel[:2,0])))
        rows.append(dict(frame=f,tusk_change_deg=[yaw,pitch],tusk_error_mm=1000*max(residual),hunters=people))
        if step%80==0:
            print('SURFACE',f,flush=True)
    folder.mkdir(exist_ok=True,parents=True)
    details=dict(samples=len(wrists),span=[wrists[0]['frame'],wrists[-1]['frame']],
        widths_mm=[min(min(r['width_mm']) for r in wrists),max(max(r['width_mm']) for r in wrists)],
        angles_deg=[min(r['angle_deg'] for r in wrists),max(r['angle_deg'] for r in wrists)],
        intersections={k:sum(v[k] for v in wrists) for k in ('torso','folds','shaft','shaft_A','shaft_B')})
    print('WRIST_CHECK',details,flush=True)
    (folder/'wrist_surface.json').write_text(json.dumps(dict(summary=details,rows=wrists),allow_nan=False))
    result=dict(frames=[rows[0]['frame'],rows[-1]['frame']],samples=len(rows),tusk_vertices=len(ids),
        left_wrist=details,
        hits=sum(v['hits'] for r in rows for v in r['hunters']),
        ivory_max_mm=max(r['tusk_error_mm'] for r in rows),
        ivory_width_deg=np.ptp([r['tusk_change_deg'] for r in rows],axis=0).tolist(),actors=[])
    for i in range(3):
        series=[r['hunters'][i] for r in rows]
        result['actors'].append(dict(
            spans={k:float(np.ptp([s[k] for s in series])) for k in
                   ('hip_cm','head_cm','pelvis_deg','shoulder_deg','pitch_deg')},
            grip_span_cm={k:float(np.ptp([s['grip_cm'][k] for s in series])) for k in series[0]['grip_cm']},
            counter=float(np.corrcoef([s['pelvis_deg'] for s in series],[s['shoulder_deg'] for s in series])[0,1])))
    print(result,flush=True)
    (folder/'skin_check.json').write_text(json.dumps(dict(summary=result,rows=rows),allow_nan=False,default=float))
    if len(wrists)!=last-first+1 or any(details['intersections'].values()) or details['angles_deg'][1]>30:
        raise RuntimeError('最後尾の左手首の検査に不合格')
    if result['hits'] or result['ivory_max_mm']>.1 or any(
            r['counter']>-.4 or r['spans']['pitch_deg']<8 for r in result['actors']):
        raise RuntimeError('表面の検査に不合格')


if __name__=='__main__':
    inspect(bpy.context.scene,Path(sys.argv[-1]))
