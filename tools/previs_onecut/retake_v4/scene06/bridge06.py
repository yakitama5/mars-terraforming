"""Scene 6のSelenographic datumと金面へ向かうガードのみ。後続の演出・カメラ生成は含まない。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base06 import *
import numpy as np
TAKE=HOME/'final01'
def verify_master(take=TAKE,approved=True):
    state=read(take/'handoff.json')
    if approved:
        ref=read(SRC6/'review.json')['finals'][-1]
        assert ref['take']==take.name and ref['verdict']=='PASS'and ref['cuts']==['PASS']*3
        assert sha(take/'handoff.json')in [*ref.values(),*ref.get('evidence',{}).values()]
    assert state['global_last_index']==2674 and state['count']==360
    assert state['mp4_sha256']==sha(take/state['mp4'])
    assert sha(take/'frames/0360.png')==state['end_png_sha256']and sha(take/'decoded/0359.png')==state['decoded_end_sha256']
    for k,v in {**state['trajectory'],**state['inputs']}.items():assert sha(BASE/k)==v,k
    assert state['actual']==state['actual_one_sided']['left']==state['actual_one_sided']['right']
    assert not any(state['actual_delta'].values())
    return state
def build(sc,folder,take=TAKE):
    import shoot06 as shot
    sc=shot.lunar_stage.prepare(sc)
    folder.mkdir(parents=True,exist_ok=True)
    shot.configure(sc,False)
    stage=shot.surface06.Mare(sc,read(shot.DIR/'geometry.json')['z'])
    shot.camera06.bake(sc,folder)
    for p in ('track.json','handles.json','shift.json'):assert sha(folder/p)==sha(take/p)
    lens=shot.gate06.Sensor(sc,HOME/'atmosphere01')
    return stage,lens
def shift(stage,folder,take=TAKE):
    """人物・記録済み変位・光・光学を同一の整数差で転写。カメラの両側接線を再設定する。"""
    import bpy,camera_c1 as c1,camera_trace
    sc=stage.sc
    patch=read(take/'handles.json')
    summaries=[]
    owners=[sc,sc.camera,sc.camera.data,*stage.root.children_recursive]
    for o in list(stage.root.children_recursive):
        if o.data:
            owners.append(o.data)
            key=getattr(o.data,'shape_keys',None)
            if key:owners.append(key)
        for slot in o.material_slots:
            if slot.material and slot.material.node_tree:owners.append(slot.material.node_tree)
    visited=set()
    for ob in owners:
        ad=ob.animation_data
        if not ad or not ad.action:continue
        assert not ad.nla_tracks and not ad.drivers
        bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
        if bag.as_pointer()in visited:continue
        visited.add(bag.as_pointer())
        for fc in bag.fcurves:
            assert not fc.modifiers and not fc.mute
            pts=fc.keyframe_points
            assert len(pts)>0
            data=np.empty((len(pts),2),'f')
            pts.foreach_get('co',data.ravel())
            times=data[:,0].copy()
            data[:,0]-=N
            pts.foreach_set('co',data.ravel())
            fc.update()
            after=np.empty_like(data);pts.foreach_get('co',after.ravel())
            assert np.array_equal(after,data)
            summaries.append(dict(id=ob.name,curve=fc.data_path,index=fc.array_index,count=len(pts),
                first=float(times[0]),last=float(times[-1]),co=hashlib.sha256(after.tobytes()).hexdigest()))
        ad.action.update_tag()
    c1.restore(sc.camera,patch,0)
    sc.frame_set(0);sc.view_layers[0].update()
    control=c1.measured(c1.controls(sc.camera),0,patch['step'],30,patch['terminal'])
    assert control['rates']==patch['post']['rates']and not any(control['delta'].values())
    for name,fc in c1.controls(sc.camera).items():
        for t,v in read(take/'track.json')['channels'][name]:assert v==fc.evaluate(t),(t,v)
    seal(folder/'channels.json',dict(channels=summaries,actual=control))
    print('VERIFIED moved',len(summaries),len(visited),flush=True)
def restore_guard(sc,folder,h,take=TAKE):
    import camera_trace
    assert sha(take/'handles.json')==h['curve_sha256']
    stage,lens=build(sc,folder,take)
    assert stage.update(N,'main')==h['lunar']['state']
    assert lens.update(N,'main')==h['lunar']['optics']
    shift(stage,folder,take)
    assert sha(folder/'channels.json')==h['lunar']['channels_sha256']
    for j in range(-128,129):
        cam=camera_trace.sample(sc,j/8,0,G0+N)
        reference=h['samples'][j+128]
        assert all(cam[k]==reference[k]for k in cam if k not in ['frame','time_s'])
    sc.frame_set(0)
    return stage,lens
def film(f,width=1280,height=720):
    from gate06 import film as field
    assert f==int(f)
    return field(N+int(f),width,height)

