"""通しG1416をローカルF0へ移し、撮影済みの同一カメラと海面を復元する。"""
from still03 import *
from night03 import drift,moon_dir,radius,center,axis,H,AZ
import swell

END=OFFSET+N
GUARD=16
GLOBAL=G0+N
def object_values(cam,f):
    q=c1.controls(cam)
    return {k:v.evaluate(f)for k,v in q.items()}

def export_track(cam,report):
    curves=c1.controls(cam)
    times=np.arange(-GUARD*8,GUARD*8+1)/8
    channels={name:[[t,fc.evaluate(END+t)]for t in times]for name,fc in curves.items()}
    return dict(global_last=GLOBAL,original=END,step=.125,channels=channels,handles=report['sha256'],
                original_radius=GUARD,original_start=END-GUARD,original_end=END+GUARD)

def camera_copy(sc,cam,record,report):
    # 転写元に評価変化を加えない。実キーを複製し、ハンドルだけを補正し直す。
    assert record['handles']==report['sha256']
    clone=cam.copy()
    clone.animation_data_clear()
    clone.data=cam.data.copy()
    clone.data.animation_data_clear()
    clone.name='Ocean boundary shifted to zero'
    sc.collection.objects.link(clone)
    for name,keys in record['channels'].items():
        attr,i=name[:-1].split('[')
        index=int(i)
        owner=clone if attr in ('location','rotation_quaternion')else clone.data
        for t,v in keys:
            if owner==clone:
                getattr(owner,attr)[index]=v
                owner.keyframe_insert(attr,index=index,frame=t)
            else:
                dest=owner.dof if attr.startswith('dof.')else owner
                prop=attr.split('.')[-1]
                setattr(dest,prop,v)
                dest.keyframe_insert(prop,frame=t)
    for fc in c1.controls(clone).values():
        for k in fc.keyframe_points:k.interpolation='LINEAR'
        fc.update()
    c1.restore(clone,report,0.)
    state=c1.measured({k:v for k,v in c1.controls(clone).items()if k in report['post']['channels']},0.,.125,30,report['terminal'])
    assert state['rates']==report['post']['rates'] and not any(state['delta'].values())
    assert values(clone,0)==report['output']
    # view_settings はカメラではなくシーン側のキー。旧地上の時刻0のEVを参照させない。
    ev=report['terminal']['exposure_ev']
    for fc in curves(sc.animation_data.action):
        if fc.data_path!='view_settings.exposure':continue
        assert all(fc.evaluate(END+t)==ev for t in np.arange(-16,16.1,.125))
        fc.keyframe_points.clear()
        for t in (-16,0,16):fc.keyframe_points.insert(t,ev,options={'FAST'})
        for k in fc.keyframe_points:k.interpolation='LINEAR'
        fc.update()
    sc.view_settings.exposure=ev
    sc.animation_data.action.update_tag()
    sc.camera=clone
    return clone,state

def rebase_air(sky):
    for obj in (sky.orb,sky.lamp,*(obj for obj,_ in sky.banks)):
        for fc in curves(obj.animation_data.action):
            for keypt in fc.keyframe_points:
                assert keypt.interpolation=='LINEAR'
                keypt.co.x-=END
            fc.update()
        obj.animation_data.action.update_tag()

def extend_air(sky,last):
    # 地上を離れた後も天体の方位は一定。雲の旧終点（F23）の後だけを伸ばす。
    if last<=23:return
    for (o,_),settings in zip(sky.banks,BANKS):
        p,q=drift(N+last,settings)
        key(o,last,location=p,rotation_quaternion=q)
        for fc in curves(o.animation_data.action):
            for point in fc.keyframe_points:point.interpolation='LINEAR'
            fc.update()

def set_time(shot,f):
    sky=shot.sky.update(N+f,'frames')
    wave=shot.water.update(420+f,f,True)
    shot.grain(GLOBAL+f)
    shot.sc.frame_set(f)
    return sky,wave

def rebuild(sc,folder,track,report):
    # folder は新規検査作業ディレクトリ。ここでは本編素材に上書きしない。
    take=Take(sc,folder)
    assert take.patch['sha256']==report['sha256']
    take.put(N,'frames')
    probe,actual=camera_copy(sc,sc.camera,track,report)
    rebase_air(take.sky)
    set_time(take,0)
    return take,probe,actual
