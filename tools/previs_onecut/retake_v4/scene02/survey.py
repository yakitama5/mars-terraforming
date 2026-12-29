"""ガードを含む全時刻で、カメラ行列と対象点を1/8コマ刻みに評価する。"""
import sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parents[1]/'v3'),str(HERE.parents[1])]
from runners import *
import render
sc=bpy.context.scene
render.metal(sc)
folder=OUT/'motion01'
from shot_path import *
from throw import world
import camera_trace,relight
import time


def survey(sc,take):
    sc.render.resolution_percentage=100
    sc.render.resolution_x=1280
    sc.render.resolution_y=720
    sc.render.pixel_aspect_x=sc.render.pixel_aspect_y=1
    sc.render.motion_blur_position='CENTER'
    make(sc)
    rims(sc)
    relight.configure(sc,'chosen')
    lamps=sorted([o for o in sc.objects if o.type=='LIGHT'],key=lambda o:o.name)
    assert len(lamps)==27
    levels=[]
    people=actors(sc)
    animal=sc.objects['Armature']
    # 一時検査で動くのはリグとカメラだけ。描画データは上書きしない。
    for obj in list(sc.objects):
        if obj.type in ('MESH','VOLUME','CURVE') and not obj.children:
            bpy.data.objects.remove(obj,do_unlink=True)
    for o in sc.objects:
        if o.type in ('MESH','VOLUME','CURVE'):o.hide_viewport=True
    rows=[]
    closest=float('inf')
    point=Vector((.85,.57,-24.))
    freeze=[]
    for tick in range(-8,GUARD*8+1):
        f=tick/8
        a=camera_trace.sample(sc,f,END,360)
        levels.append([[o.data.energy,*o.data.color,*sum([list(r) for r in o.matrix_world],[])]for o in lamps])
        eye=sc.camera.matrix_world.copy()
        clip=Matrix(a['projection'])@eye.inverted()
        def screen(w):
            p=clip@w.to_4d()
            return [float((1+p.x/p.w)*640),float((1-p.y/p.w)*360),float(p.w)]
        a['static_ground_px']=screen(point)
        if 535.75<=f<=545.25:
            freeze.append(np.array([*sum(a['camera_world'],[]),*sum(a['projection'],[]),a['focus_m'],a['fstop'],*a['static_ground_px']]))
        if f>=405:
            a['height_m']=ground(eye.translation)
            a['animal']={}
            for name in ['tripo::Head_1','tripo::Spine_0','tripo::Spine_4','bone_18']:
                position=world(animal,name)
                a['animal'][name]=dict(p=list(position),px=screen(position))
        if f>=560:
            for i,(arm,staff,arms) in people.items():
                body={}
                for name in ('Head','Pelvis','L_Foot','R_Foot','L_Hand','R_Hand','R_Upperarm','R_Forearm','L_Upperarm','L_Forearm'):
                    body[name]=world(arm,name)
                for name,x in zip(('butt','tip','grip'),[*staff['extent'],next(iter(staff['holds'].values()))]):
                    body[name]=staff.matrix_world@Vector((x,0,0))
                a['ABC'[i-1]]=dict(points={k:list(v)for k,v in body.items()},px={k:screen(v)for k,v in body.items()})
                if i==2:
                    p=eye.translation-body['Pelvis']
                    a['camera_relative_rdu']=[p.dot(R),p.dot(D),p.z]
                    a['flight_ground_m']=[ground(body[x])for x in ('butt','grip','tip')]
        rows.append(a)
        if tick%800==0:print('TRACE',f,flush=True)
    np.savez(take/'lamps.npz',names=np.array([o.name for o in lamps]),frames=np.arange(-8,GUARD*8+1)/8,
             data=np.asarray(levels,dtype=np.float32))
    hold=np.max(np.ptp(freeze,axis=0))
    print("DELTA",np.ptp(freeze,axis=0).tolist(),flush=True)
    assert hold==0.
    edge=camera_trace.measure(rows,END)
    print('TRIPOD',len(freeze),hold,flush=True)
    save(take/'camera.json',dict(rows=rows,tripod_samples=len(freeze),tripod_max_change=hold,
                                 one_sided=edge['one_sided'],terminal=edge['terminal'],last_interval=edge['last_interval']))
    for f in range(590,735,8):
        a=next(r for r in rows if r['frame']==f)
        print('PROJ',f,*[[round(q)for q in a[k]['px']['Head'][:2]] for k in 'ABC'],flush=True)
    print('END',edge['last_interval'],flush=True)


if __name__=='__main__':
    take=OUT/sys.argv[sys.argv.index('--')+1]
    take.mkdir(exist_ok=True)
    survey(sc,take)
