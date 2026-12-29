"""風のシェイプキーを保持して主穂の147粒と支持枝のキャッシュを適用。"""
import numpy as np
from stem_model import SCALE,read
from pathlib import Path
OUT=Path(__file__).resolve().parents[2]/"assets/v6_retake_assets/scene02/branch08"

LINK='Wild oat • pedicels'


def install(sc,seed,c,folder):
    import bpy
    import sys
    from gust_rig import seedbed
    from stem_rig import seedbed as original
    # 第1コマでは草原全体がZ方向に1/1000まで縮んでいる。
    # 植え替えの差分は葉の位置を採取した接地コマの座標系で求める。
    previous=sc.frame_current,sc.frame_subframe
    try:
        sc.frame_set(541)
        ob=sc.objects['Steppe 0']
        basis=np.asarray(ob.matrix_world)[:3,:3]
        vertical=float(np.linalg.norm(basis[:,2]))
        assert abs(vertical-1.)<1.e-5,vertical
        garden=original(sc)
        garden["new"]=seedbed(sc)
        if "--relocate" not in sys.argv: garden['patch']=trim(sc)
        garden['plant_frame']=541
        garden['plant_z_scale']=vertical
    finally:
        sc.frame_set(previous[0],subframe=previous[1])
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
    assert c.digest(OUT/'locations.json')==c.digest(OUT.parent/'branch07'/'locations.json')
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
    assert v['patch']==c.digest(OUT/'patch.json')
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



def trim(sc):
    # 進路の6株を移し、短草2枚を元の根から短く育てる。拍や時刻で変えない。
    from footing import get_xyz
    record=read(OUT/'patch.json')
    tally={}
    for label,name,n in [('ids','Steppe 0',14),('layer1','Steppe 1',12),('grass','Short sward • seedbed',10)]:
        sel=np.asarray(record[label],dtype=int)
        if not len(sel):continue
        ob=sc.objects[name]
        ks=ob.data.shape_keys.key_blocks
        roots=get_xyz(ks[0].data).reshape(-1,n,3)[sel,:2].mean(1,keepdims=True)
        if label=='ids':
            from bedding import ground
            before=np.array(record['roots'])
            inside=np.array(record['affected'])
            new=before.copy()
            rng=np.random.default_rng(8711)
            new[inside,:2]=rng.uniform([.50,.36],[.63,.58],(inside.sum(),2))
            new[~inside,:2]=rng.uniform([-.45,.19],[-.24,.4],((~inside).sum(),2))
            new[:,2]+=ground(new)-ground(before)
            move=(new-before)@np.linalg.inv(np.array(ob.matrix_world)[:3,:3]).T
        for key in ks:
            q=get_xyz(key.data).reshape(-1,n,3)
            if label=="ids":q[sel]+=move[:,None]
            else:q[sel]=roots+.22*(q[sel]-roots)
            key.data.foreach_set('co',q.astype('f').ravel())
        ob.data.update()
        tally[name]=len(sel)
    return tally
