"""風のシェイプキーを保持して主穂の147粒と支持枝のキャッシュを適用。"""
import numpy as np
from stem_model import SCALE,read
from pathlib import Path
OUT=Path(__file__).resolve().parents[2]/"assets/v6_retake_assets/scene02/branch07"

LINK='Wild oat • pedicels'


def install(sc,seed,c,folder):
    import bpy
    import sys
    from stem_rig import seedbed as original
    garden=original(sc)
    if "--identify" not in sys.argv:garden['new']=seedbed(sc)
    # カメラ前の穂だけ遅い斜光を受ける。辺の透過と籾の明度差を確保。
    rim=bpy.data.lights['Late sun through oats']
    rim.animation_data_clear()
    for f,ev in [(370,0.),(399,9.6),(451,10.1),(510,9.6),(541,6.4),(556,0.)]:
        rim.energy=ev
        rim.keyframe_insert('energy',frame=f)
    from footing import get_xyz
    store=OUT/'grains.npz'
    cache=np.load(store)
    initial=cache['initial']
    xyz=cache['xyz']
    frames=cache['frames'].copy()
    targets=cache['targets']
    assert np.linalg.norm(np.array(seed.location)-cache['root'])<.00001
    keys=seed.data.shape_keys
    # I01g の曲げキーを非活性とし、茎の節・小穂・籾の位置を同時に再生。
    for k in keys.key_blocks:
        if k.name.startswith('Panicle '):k.mute=True
    wind=[]
    for k in list(keys.key_blocks)[:3]:
        before=get_xyz(k.data)*SCALE
        delta=before-xyz
        moved=initial.copy()
        moved[:210]+=delta[:210]
        moved[210:]+=delta[210:216].mean(0)
        k.data.foreach_set('co',(moved[:9255]/SCALE).astype('f').ravel())
        wind.append(moved[9255:]/SCALE)
    seed.data.vertices.foreach_set('co',(initial[:9255]/SCALE).astype('f').ravel())
    seed.data.update()
    mesh=bpy.data.meshes.new(LINK)
    quads=[(i+j,i+(j+1)%5,i+5+(j+1)%5,i+5+j)for k in range(147) for i in range(k*25,k*25+20,5) for j in range(5)]
    mesh.from_pydata(wind[0].tolist(),[],quads)
    mesh.materials.append(seed.data.materials[0])
    mesh.polygons.foreach_set('use_smooth',np.ones(len(quads),bool))
    mesh.update()
    stalk=bpy.data.objects.new(LINK,mesh)
    for group in seed.users_collection:group.objects.link(stalk)
    stalk.parent=seed
    for k,v in zip(list(keys.key_blocks)[:3],wind):
        added=stalk.shape_key_add(name=k.name,from_mix=False)
        added.data.foreach_set('co',v.astype('f').ravel())
        if k.name.startswith('Wind'):
            added.slider_min=-1.
            fc=added.driver_add('value')
            var=fc.driver.variables.new()
            var.name='weight'
            var.type='SINGLE_PROP'
            ref=var.targets[0]
            ref.id_type='KEY'
            ref.id=keys
            ref.data_path=k.path_from_id('value')
            fc.driver.expression='weight'
    for o in [seed,stalk]:
        for i,(t,p) in enumerate(zip(frames,targets)):
            if not i:continue
            k=o.shape_key_add(name=f'Grain {i:03}',from_mix=False)
            v=(p[:9255] if o==seed else p[9255:])/SCALE
            k.data.foreach_set('co',v.astype('f').ravel())
            for j in range(i-1,min(i+2,len(frames))):
                k.value=float(i==j)
                k.keyframe_insert('value',frame=float(frames[j]))
        ad=o.data.shape_keys.animation_data
        for fc in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
            if 'Grain 'not in fc.data_path:continue
            for k in fc.keyframe_points:k.interpolation='LINEAR'
            fc.update()
        o.data.update()
    return dict(garden=garden,cache=c.digest(store),count=147,frames=len(frames),axis='support planes',link=LINK)


def apply(sc,seed,c,folder):
    # 撮影済みの測定値と形状キャッシュを混ぜない。
    receipt=read(OUT/'summary.json')
    v=receipt['stats']
    assert v['sha256']==c.digest(OUT/'grains.npz')
    assert v['plants']==c.digest(OUT/'locations.json')
    assert v['pairs']==10731 and not any(v[k] for k in ('wind_unresolved','unresolved','early','outside'))
    assert v['onset_hits'] and v['grain_min_mm']>0 and v['twig_min_mm']>0
    record=install(sc,seed,c,folder)
    c.write(folder/'grain-report.json',receipt)
    actual={r['frame']:r for r in read(OUT/'measured.json')['rows']}
    events=c.read(folder/'reed.json')
    support=c.read(folder/'support.json')
    for r in [*events,*support['rows']]:
        if r['frame'] in actual:
            d=actual[r['frame']]
            r.update({k:d[k]for k in ('tip_mm','ear_mm','supports_mm','contact_count','length')})
            r.update(ear_gap_mm=d['ear_mm'][0],hits=d['body_hits'])
    c.write(folder/'reed.json',events)
    c.write(folder/'support.json',support)
    return record


def seedbed(sc):
    # 荷重を掛ける前に草株を植える。根の初期位置だけを変え、風、踏圧は共通の評価に渡す。
    from footing import get_xyz
    from bedding import ground
    o=sc.objects['Steppe 0']
    keys=o.data.shape_keys.key_blocks
    values=read(OUT/'locations.json')
    # 踏圧圏外の草は根まわりで丈を抑える。風の形状にも等しく適用する。
    for name,n,which in [('Steppe 1',12,'layer1'),('Short sward • seedbed',10,'grass')]:
        bed=sc.objects[name]
        sel=np.asarray(values[which],dtype=int)
        for key in bed.data.shape_keys.key_blocks:
            q=get_xyz(key.data).reshape(-1,n,3)
            hub=q[sel,:2].mean(1,keepdims=True)
            q[sel]=hub+.26*(q[sel]-hub)
            key.data.foreach_set('co',q.astype('f').ravel())
        bed.data.update()
    if not values['ids']:return dict(blades=0)
    ids=np.asarray(values['ids'])
    inside=np.asarray(values['affected'])
    root=np.array(values['roots'])
    rng=np.random.default_rng(183)
    target=root.copy()
    target[inside,:2]=rng.uniform([.48,.29],[.723,.711],(inside.sum(),2))
    target[~inside,:2]=rng.uniform([-.46,.19],[-.24,.432],((~inside).sum(),2))
    target[:,2]+=ground(target)-ground(root)
    local=(target-root)@np.linalg.inv(np.asarray(o.matrix_world)[:3,:3]).T
    for key in keys:
        q=get_xyz(key.data).reshape(-1,14,3)
        q[ids]+=local[:,None]
        key.data.foreach_set('co',q.astype('f').ravel())
    o.data.update()
    return dict(blades=len(ids),source='branch07/locations.json')
