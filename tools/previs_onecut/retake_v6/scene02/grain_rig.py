"""風のシェイプキーを保持して主穂の147粒と支持枝のキャッシュを適用。"""
import numpy as np
from grains import K,IDX,SCALE,OUT,unit,read

LINK='Wild oat • pedicels'


def twig(p):
    # 籾の付け根を下から支える細い小枝を、元の小穂の第1・第2節から出す。
    start=p[288:].reshape(49,183,3)[:,:18].reshape(49,3,6,3).mean(2)
    f=np.array([.46,.66,.85])/.68
    t=np.clip(f,0.,1.)[None,:,None]
    a=(start[:,:1]*(1.-t)+start[:,1:2]*t)
    a[:,2]=start[:,1]*.47+start[:,2]*.53
    a=a.reshape(147,3)
    b=p[K[:,:9]].mean(1)
    tip=p[K[:,18:27]].mean(1)
    v=unit(b-tip)
    s=np.linspace(0.,1.,5)[None,:,None]
    line=a[:,None]*(1.-s)+b[:,None]*s+4*s*(1-s)*(.00068*v[:,None])
    # 同じ面順序で追従。端点は節と籾の中心に一致させる。
    angle=np.arange(5)*np.pi*2/5
    axis=unit(p[IDX+21]-p[IDX+18])
    other=unit(np.cross(v,axis))
    tube=np.cos(angle)[None,:,None]*axis[:,None]+np.sin(angle)[None,:,None]*other[:,None]
    return (line[:,:,None,:]+tube[:,None,:,:]*(.00031-.0001*s)[:,:,None,:]).reshape(-1,3)


def install(sc,seed,c,folder):
    import bpy
    from footing import get_xyz
    from grains import OUT
    store=OUT/'grains.npz'
    cache=np.load(store)
    initial=cache['initial']
    xyz=cache['xyz']
    frames=cache['frames']
    targets=cache['targets']
    assert np.linalg.norm(np.array(seed.location)-cache['root'])<.00001
    keys=seed.data.shape_keys
    # I01g の曲げキーを非活性とし、茎の節・小穂・籾の位置を同時に再生。
    for k in keys.key_blocks:
        if k.name.startswith('Panicle '):k.mute=True
    wind=[]
    for k in list(keys.key_blocks)[:3]:
        before=get_xyz(k.data)*SCALE
        moved=initial+before-xyz
        k.data.foreach_set('co',(moved/SCALE).astype('f').ravel())
        wind.append(twig(moved)/SCALE)
    seed.data.vertices.foreach_set('co',(initial/SCALE).astype('f').ravel())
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
            if t<538.625:continue
            k=o.shape_key_add(name=f'Grain {i:03}',from_mix=False)
            v=(p if o==seed else twig(p))/SCALE
            k.data.foreach_set('co',v.astype('f').ravel())
            for j in range(i-1,min(i+2,len(frames))):
                k.value=float(i==j)
                k.keyframe_insert('value',frame=float(frames[j]))
        ad=o.data.shape_keys.animation_data
        for fc in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
            if 'Grain 'not in fc.data_path:continue
            for k in fc.keyframe_points:k.interpolation='CONSTANT' if k.co.x==538.5 else 'LINEAR'
            fc.update()
        o.data.update()
    return dict(cache=c.digest(store),count=147,frames=len(frames),axis='support planes',link=LINK)


def apply(sc,seed,c,folder):
    # 撮影済みの測定値と形状キャッシュを混ぜない。
    receipt=read(OUT/'summary.json')
    v=receipt['stats']
    assert v['sha256']==c.digest(OUT/'grains.npz')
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
