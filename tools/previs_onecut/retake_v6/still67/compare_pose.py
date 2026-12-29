"""旧運指の原型検査を独立して残し、照合後は新運指の頂点が全点一致することを確認。"""
from hashlib import sha256
import numpy as np
from candidate import curves, RIG, BODY
from thought64 import gesture
from knuckle40 import fingers
from turnback09 import ROOT
import frame04


def install(shot):
    rig=shot.sc.objects[RIG]
    action=rig.animation_data.action
    rotations={rig.pose.bones[f'L_{digit}{segment}'].path_from_id('rotation_quaternion')
               for digit in gesture.POSE for segment in (1,2,3)}
    controls=[c for c in curves(action) if c.data_path in rotations]
    assert len(controls)==48 and len({(c.data_path,c.array_index)for c in controls})==48

    def snapshot():
        keys=[]
        for c in controls:
            values=np.empty((len(c.keyframe_points),2),'f')
            c.keyframe_points.foreach_get('co',values.ravel())
            keys.append(values)
        return keys

    def load(sh,values):
        for c,v in zip(controls,values,strict=True):
            c.keyframe_points.foreach_set('co',v.ravel())
            c.update()
        action.update_tag()
        sc=sh.sc
        sc.frame_set(sc.frame_current,subframe=sc.frame_subframe)
        sh.office.update()

    before=snapshot()
    gesture.install(shot)
    after=snapshot()
    for prior,current in zip(before,after,strict=True):
        assert np.array_equal(prior[:,0],current[:,0])
        assert np.array_equal(prior[prior[:,0]>=157],current[current[:,0]>=157])
    assert any(not np.array_equal(a,b)for a,b in zip(before,after,strict=True))
    original=frame04.mesh_probe

    def vertices(sh):
        sh.office.update()
        ob=sh.sc.objects[BODY].evaluated_get(sh.office.depsgraph)
        return fingers.read(ob.data,'position').copy()

    def inspect(sh,f):
        sh.pose_comparison=None
        if f>=157 or not (ROOT/f'motion12/{round(f*32):07}.npz').exists():
            return original(sh,f)
        planned=vertices(sh)
        try:
            load(sh,before)
            check=original(sh,f)
            assert check is not None
            raw=vertices(sh)
        finally:
            load(sh,after)
        returned=vertices(sh)
        assert np.array_equal(returned,planned), (f,np.max(np.abs(returned-planned)))
        assert all(np.array_equal(a,b)for a,b in zip(after,snapshot(),strict=True))
        diff=np.linalg.norm(raw-planned,axis=1)
        changed=int(np.count_nonzero(diff))
        sh.pose_comparison=dict(frame=f,original=sha256(raw.tobytes()).hexdigest(),
                                revised=sha256(planned.tobytes()).hexdigest(),
                                restored=sha256(returned.tobytes()).hexdigest(),
                                count=len(raw),changed=changed)
        print('VERIFIED thought',f,len(raw),changed,flush=True)
        return check
    frame04.mesh_probe=inspect
