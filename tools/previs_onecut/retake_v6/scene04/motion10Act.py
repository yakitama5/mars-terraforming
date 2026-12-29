"""原板の手の演技を更新。カメラと接触面は原板と同じ検証座標で照合。"""
import bpy,numpy as np
from candidate import key_pose,roll
from turnback09 import sew,ROOT,BAND

def apply(sc):
    key_pose(sc)
    roll(sc)
    from fingertip import pads
    pads(sc)
    sew(sc)
    from release09 import balance
    balance(sc)
    from motion10Pose import adjust
    return adjust(sc)

def performance(shot):
    import frame04
    from frame04 import ROTATION,LOCATION,BODY
    from desk_check import coords
    if bpy.context.window.view_layer!=shot.office:bpy.context.window.view_layer=shot.office
    frame04.room.available(shot.office,shot.study.actor,True)
    shot.sc.frame_set(120)
    shot.office.update()
    apply(shot.sc)
    from guide04 import seat
    from guide_blade import bevel
    from repose08 import amend
    # 原板の作業座標で面取りと退避を計算する。ワールド回転を一度経由すると
    # 軸方向の端数が、窓のある94m地点では1 ULPの位置差になる。
    parent=shot.study.room
    original=parent.rotation_quaternion.copy()
    assert parent.rotation_mode=='QUATERNION'
    try:
        parent.rotation_quaternion=(1.,0.,0.,0.)
        seat(shot.sc)
        bevel(shot.sc)
        amend(shot.sc)
    finally:
        parent.rotation_quaternion=original
    shot.sc.frame_set(120)
    shot.office.update()
    from fingertip import enamel
    enamel(shot.sc)
    from motion10Ink import setup
    setup(shot)
    def witness(sh,f):
        path=ROOT/f'motion10/{round(f*32):07}.npz'
        if not path.exists():return None
        sh.office.update()
        sc=sh.sc
        def tool(k):return next(o for o in sc.objects[k].children_recursive if o.type=='MESH')
        result={}
        with np.load(path)as ref:
            for k,o in [('xyz',sc.objects[BODY]),('pen',tool(frame04.room.PENCIL)),('rule',tool(frame04.room.RULER)),('band',sc.objects[BAND])]:
                ob=o.evaluated_get(sh.office.depsgraph)
                xyz=(coords(ob.data,ob.matrix_world)-np.array(LOCATION))@np.asarray(ROTATION.to_matrix())
                other=ref[k]
                if k=='band':
                    # Blenderの細分で追加する辺の中点は、並列度によって配列順だけが変わる。
                    # 頂点数、対応の全単射、最大距離をすべて検査する。
                    from mathutils.kdtree import KDTree
                    assert len(xyz)==len(other)
                    tree=KDTree(len(other))
                    for i,p in enumerate(other):tree.insert(p,i)
                    tree.balance()
                    match=np.array([tree.find(p)[1]for p in xyz])
                    assert len(np.unique(match))==len(xyz)
                    other=other[match]
                error=1000*np.linalg.norm(xyz-other,axis=1)
                d=float(np.max(error))
                if k=='xyz':
                    # 94m地点のfloat32座標で1 ULPは約0.00763mm。追加した指側面と
                    # 鉛筆近接で再評価する点に限り1 ULPと他軸分を合わせて0.010mm。
                    changed=np.zeros(len(error),bool)
                    for tag in ('Lateral contour','Writing pad'):
                        values=np.empty(len(error),'f')
                        ob.data.attributes[tag].data.foreach_get('value',values)
                        changed|=values!=0.
                    assert error[~changed].max()<=.001,(f,k,d,'outside fingers')
                    assert d<=.010,(f,k,d,'fingers')
                else:assert d<=.001,(f,k,d)
                result[k]=d
        return result
    frame04.mesh_probe=witness
