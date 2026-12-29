"""接触後の穂の慣性、追視の余白、倒れた穂を育った位置のまま見せる地形。"""
import bpy,numpy as np
from footing import get_xyz,world
import tremor,lens
from settle import pose,SCALE,BASE,read,ease


def choose():
    path=BASE/'branch02'
    score,filename=read(path/'rank.json')[0]
    trial=read(path/filename)
    assert all(r['in_frame']>.95 for r in trial['rows']if r['frame']>=542.)
    assert min(trial['shutter_px'])>1
    assert all(r['before'] or r['impulse']==0 for r in trial['rows'])
    assert all(not r['pressure']for r in trial['rows']if r['frame']<=541)
    return trial,path/filename


def prepare(c):
    trial,_=choose()
    tremor.HERO_TRIANGLE=trial['triangle']
    lens.ROOT=np.asarray(trial['root'])
    orig=c.footing.prepare
    def fieldwork(sc,field):
        sc.frame_set(541)
        s=surroundings(sc,field,trial)
        qa,saved=orig(sc,field)
        qa['margin']=s
        return qa,saved
    c.footing.prepare=fieldwork


def surroundings(sc,field,trial):
    # 元から短い草の斜面を着地の奥に残す。踏圧チャンネルへは書かない。
    target=np.array(trial['root'][:2])
    a=np.deg2rad(trial['azimuth'])
    mid=target-.49*np.array([np.sin(a),np.cos(a)])
    lower=np.array([-.104,-.606])
    col=mid-lower
    def height(xy):
        d=xy[:,:2]-lower
        u=(d@col)/(col@col)
        v=np.linalg.norm(d-u[:,None]*col,axis=1)
        ripple=np.sin(13*d[:,0]+8*d[:,1])*np.cos(14*d[:,1]+3*d[:,0])
        band=ease((.37+.044*ripple-v)/.25)*ease((u-.28)/.35)*ease((1.42-u)/.27)
        return 1-(.82-.06*ripple)*band
    log={}
    for i,n in enumerate((14,12,8,6)):
        o=sc.objects[f'Steppe {i}']
        keys=o.data.shape_keys.key_blocks
        p=get_xyz(keys[0].data)
        roots=.5*(p[::n]+p[1::n])
        gain=height(world(roots,o))
        log[o.name]=int((gain<.98).sum())
        scale=np.repeat(gain,n)[:,None]
        base=np.repeat(roots,n,axis=0)
        for k in keys:
            if k==keys[0] or k.name.startswith('Wind'):
                k.data.foreach_set('co',(base+(get_xyz(k.data)-base)*scale).astype('f').ravel())
    for ob,mesh,pts,attrs in field.layers:
        gain=height(world(pts,ob))
        size=attrs['tuft_size'][2]
        size*=gain[:,None]
        log[ob.name]=int((gain<.98).sum())
    return log


def install(sc,seed,c,folder,supported=False):
    trial,path=choose()
    events=trial['rows']
    # 進路左の株は同じ位置から毎コマ動く。初めから短い草丈にして中央の空間を保つ。
    for i,h in enumerate((.50,.61,.48,.57,.405)):
        sc.objects[f'Wind oat {i:02}'].delta_scale=(.69,.69,h)
    lamp=sc.objects['Hoof • pale light rebounding off the patch']
    seats=lamp.light_linking.receiver_collection
    if seed.name not in seats.objects:seats.objects.link(seed)
    if supported=="panicle":
        import lodgings
        return lodgings.lay(sc,seed,c,folder,trial,path)
    if supported:
        import bedding
        return bedding.lay(sc,seed,c,folder,trial,path)
    xyz=np.array(lens.GEOMETRY[0])*SCALE
    root=np.array(seed.location)
    keys=seed.data.shape_keys
    unique=sorted({tuple(r['curve'])for r in events if r['bend_deg']})
    for i,state in enumerate(unique):
        curr=seed.shape_key_add(name=f'Driven bend {i:02}',from_mix=False)
        vertices=pose(xyz,root,trial['azimuth'],np.array(state))
        curr.data.foreach_set('co',(vertices/SCALE).astype('f').ravel())
        for row in events:
            curr.value=float(tuple(row['curve'])==state)
            curr.keyframe_insert('value',frame=row['frame'])
    a=keys.animation_data
    fc=a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves
    for channel in fc:
        for k in channel.keyframe_points:
            if 'Wind' in channel.data_path:k.co.y*=1-tremor.ease(k.co.x-541)
            k.interpolation='CONSTANT' if 'Wind' not in channel.data_path and k.co.x==trial['onset']-.125 else 'LINEAR'
        channel.update()
    c.write(folder/'reed.json',events)
    return dict(file=str(path),sha256=c.digest(path),azimuth=trial['azimuth'],triangle=trial['triangle'],
                shutter_px=trial['shutter_px'],key=trial['key'])
