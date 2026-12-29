"""肘を曲げた側に布の余りを移す。元の65骨の姿勢を8分の1コマごとに採寸。"""
import numpy as np
import deposit
from stunt06 import raw,rig,pose,unit,HOME,read,dump,sha
from pathlib import Path

def ease(q):
    v=np.clip(q,0.,1.)
    return v*v*(3.-2.*v)

def tucks(points,weights,side):
    k=side+'Arm'
    m=np.array(rig[k]['rest'])
    axial=(points-m[:3,3])@np.linalg.inv(m[:3,:3]).T
    u=axial[:,1]/rig[k]['length']
    polar=np.arctan2(axial[:,0],axial[:,2])
    angle=polar-(1.19 if side=='Right' else 1.75)
    a=np.arctan2(np.sin(angle),np.cos(angle))
    # 折り返した布は腕の内側に偏り、引っ張られる背面では消える。
    active=ease((weights[:,raw['groups'].index(k)]-.24)/.54)*ease((1.51-abs(a))/.59)
    active*=ease((u-.31)/.18)*ease((1.038-u)/.17)
    radial=axial[:,[0,2]]@m[:3,[0,2]].T
    radial/=np.maximum(.048,np.linalg.norm(radial,axis=1))[:,None]
    folds=np.zeros_like(u)
    for idx,(center,width,tilt,amp) in enumerate([(.541,.071,.11,.0084),(.708,.05,-.023,.0094),(.866,.074,-.11,.0071)]):
        line=center+tilt*a+.035*np.sin(3.1*a+idx*1.42)
        t=(u-line)/width
        roll=.76+.24*np.cos(a*3.38-idx*1.7)
        folds+=amp*roll*(np.exp(-t*t)-.76*np.exp(-((t-.99)*1.33)**2))
    return radial*(.827*folds*active)[:,None]

# Claude Code Opus 5.6 に依頼した全頂点の座標転送と読み戻し。
def add_delta(obj, delta, name):
    me = obj.data
    if obj.type != 'MESH' or me.is_editmode or not me.shape_keys:
        raise ValueError("オブジェクトモードの、シェイプキーを持つメッシュが必要です")
    basis, nv = me.shape_keys.reference_key, len(me.vertices)
    d = np.asarray(delta, dtype=np.float32)
    if d.ndim != 2 or d.shape[1] != 3 or len(d) > nv or not np.isfinite(d).all():
        raise ValueError(f"変位が不正です: shape={d.shape}, 頂点数={nv}")
    n = len(d)
    base = np.empty(nv * 3, dtype=np.float32)
    basis.data.foreach_get("co", base)
    target, back = base.copy(), np.empty_like(base)
    target[:n * 3] += d.ravel()
    kb = obj.shape_key_add(name=name, from_mix=False)
    kb.relative_key, kb.value = basis, 0.0
    kb.data.foreach_set("co", target)
    kb.data.foreach_get("co", back)
    if not (np.array_equal(back, target) and np.array_equal(back[n * 3:], base[n * 3:])):
        obj.shape_key_remove(kb)
        raise RuntimeError("シェイプキーの検証に失敗しました")
    me.update()
    return kb

def cache():
    deposit.choose(5)
    bed=deposit.ground.DIR
    # 手袋の分割と補修を済ませた採用原板の3万9743頂点に合わせる。
    with np.load(HOME/'sky720/body.npz')as src:
        points,weights=src['points'],src['weights']
    assert points.shape==(39743,3) and weights.shape==(39743,len(raw['groups']))
    soil=read(bed/'geometry.json')['z']
    times=np.arange(-130,3011)/8
    sides=['Right','Left']
    angles=[]
    for f in times:
        p,_,_=pose(f,soil)
        row=[]
        for s in sides:
            a,b,c=[p[s+k] for k in ('Arm','ForeArm','Hand')]
            row.append(np.degrees(np.arccos(np.clip(unit(b-a)@unit(c-b),-1,1))))
        angles.append(row)
    angles=np.asarray(angles)
    activation=ease((angles-38.)/47.)
    record={}
    data=dict(times=times,activation=activation)
    for i,s in enumerate(sides):
        data[s]=tucks(points,weights,s)
        size=np.linalg.norm(data[s],axis=1)*1000.
        assert (size>.5).sum()>60 and size.max()<10
        record[s]=dict(moving=int((size>.5).sum()),maximum=float(size.max()),
            degrees={str(f):float(angles[f*8+130,i]) for f in (94,128,144,183,329,360)},
            amplitude={str(f):float(activation[f*8+130,i]) for f in (94,128,144,183,329,360)})
    print(record,flush=True)
    np.savez(bed/'flexion.npz',**data)
    dump(bed/'flexion.json',dict(results=record,keys=len(times),vertices=len(points),pattern=sha(HOME/'sky720/body.npz'),cache=sha(bed/'flexion.npz'),source=sha(Path(__file__))))

def apply(body):
    bed=deposit.ground.DIR
    info=read(bed/'flexion.json')
    assert info['cache']==sha(bed/'flexion.npz') and info['source']==sha(Path(__file__))
    m=np.array(raw['objects'][body.name]['source'])[:3,:3]
    keys=body.data.shape_keys
    assert info['vertices']==len(body.data.vertices) and info['pattern']==sha(HOME/'sky720/body.npz')
    with np.load(bed/'flexion.npz')as data:
        for i,side in enumerate(('Right','Left')):
            delta=data[side]@np.linalg.inv(m).T
            assert len(delta)==len(body.data.vertices)
            key=add_delta(body,delta,side+' inner elbow compression')
            key.value=float(data['activation'][0,i])
            key.keyframe_insert('value',frame=float(data['times'][0]))
            bag=keys.animation_data.action.layers[0].strips[0].channelbag(keys.animation_data.action_slot)
            fc=next(c for c in bag.fcurves if c.data_path==key.path_from_id('value'))
            pts=fc.keyframe_points
            pts.add(len(data['times'])-1)
            pts.foreach_set('co',np.column_stack((data['times'],data['activation'][:,i])).astype('f').ravel())
            for point in pts:point.interpolation='LINEAR'
            fc.update()
    keys.animation_data.action.update_tag()
    return info

if __name__=='__main__':cache()
