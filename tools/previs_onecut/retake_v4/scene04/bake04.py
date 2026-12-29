"""同じ連続動作を本編と検査の双方で評価できるよう、クォータニオンを揃えて実キーに保存。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from limits04 import *
from retime import curves
from source04 import save
from time import monotonic
def grid():
    times=set(range(-1,496))
    for a,b,d in [(129,215,8),(215,322,4),(322,444,4)]:
        times.update(i/d for i in range(a*d,b*d+1))
    return sorted(times)
def sight(sc):
    tree=sc.objects[BODY].active_material.node_tree
    channels={n.label:n.outputs[0]for n in tree.nodes if n.label in ['S04_GazeX','S04_GazeY']}
    assert len(channels)==2
    changed=[]
    for fc in curves(tree.animation_data.action):
        if not any(fc.data_path==socket.path_from_id('default_value')for socket in channels.values()):continue
        values=[(k,fc.evaluate(k.co.x+22.))for k in fc.keyframe_points if 130<=k.co.x<=164]
        for k,value in values:k.co.y=value
        fc.update()
        changed.append(fc.data_path)
    assert len(changed)==2
    return changed

def bake(sc,test):
    start=monotonic()
    r=Strict(sc)
    gaze=sight(sc)
    timeline=grid()
    data={}
    def capture(obj,n,**args):
        for k,v0 in args.items():
            v=list(v0)
            if k=='rotation_quaternion'and obj.name in ('L_Hand','R_Hand'):
                continue
            setattr(obj,k,v)
            slot=data.setdefault((obj,k),{})
            slot[n]=v
    drafting.key=capture
    angles_log={}
    for i,f in enumerate(timeline):
        r.frame(f)
        angles_log[f]={side:as_list(r.commands[side])for side in 'LR'}
    print('POSES',len(timeline),len(data),round(monotonic()-start,2),flush=True)
    for (obj,prop),values in data.items():
        assert list(values.keys())==timeline
        v=np.array(list(values.values()))
        if prop=='rotation_quaternion':
            for j in range(1,len(v)):
                if v[j-1].dot(v[j])<0:v[j]*=-1
        setattr(obj,prop,v[0].tolist())
        if np.max(np.ptp(v,axis=0))<1.e-8:continue
        obj.keyframe_insert(prop,frame=timeline[0])
        owner=obj.id_data
        path=obj.path_from_id(prop)
        keyset=[fc for fc in curves(owner.animation_data.action)if fc.data_path==path]
        assert len(keyset)==v.shape[1]
        for fc in keyset:
            points=fc.keyframe_points
            points.add(len(timeline)-1)
            co=np.column_stack((timeline,v[:,fc.array_index])).astype('f')
            points.foreach_set('co',co.ravel())
            for k in points:k.interpolation='LINEAR'
            fc.update()
        owner.animation_data.action.update_tag()
    drafting.key=r.realkey
    sc.frame_set(115)
    bpy.context.view_layer.update()
    output=HAND/('test.blend'if test else 'animated.blend')
    meta=dict(frames=timeline,limits=r.limits,gaze=gaze,neutral={s:list(q)for s,q in r.neutral.items()},
                   palm={s:list(q)for s,q in r.palm.items()},commands=angles_log,
                   source=sha(Path(bpy.data.filepath)),inputs={p.name:sha(p)for p in (HAND/'seated.json',HAND/'supports.json',HAND/'opening.json')},
                   files={str(p.relative_to(BASE)):sha(p)for p in [LOCAL/n for n in (
                       'bake04.py','limits04.py','reach04.py','pickup04.py','arcs04.py','pose04.py','support04.py',
                       'stabilize04.py','tripod04.py','jaw04.py','fingers04.py','grasp04.py','source04.py','basis04.py',
                       'restage04.py','digit_pose04.py','separate04.py','pads04.py','weights04.py','tissue04.py','pinch04.py','chin04.py')]})
    dump(output.with_suffix('.json'),meta)
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    save(output)
    print('BAKE',output,sha(output),round(monotonic()-start,3),flush=True)
if __name__=='__main__':bake(bpy.context.scene,Path(bpy.data.filepath).stem=='probe')
