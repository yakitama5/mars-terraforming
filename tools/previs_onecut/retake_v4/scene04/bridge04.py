"""S4の承認済み主光路と未締結の発射台を、ガードごと新時計f=0へ移す。"""
from fixed04 import *
from transfer03 import array_hash,matrix
from guard04 import scale_slope
GLOBAL=G0+N
def hardware(shot):
    c=shot.cape
    pool={c.root,*c.vehicle.objects,*c.coast.objects,*shot.build.ribs.objects}
    # 親にだけマトリクスがある機材も明示的に含める。
    for o in tuple(pool):
        while o.parent:
            o=o.parent
            pool.add(o)
    return sorted(pool,key=lambda o:o.name)
def animated(shot):
    actions={}
    for obj in hardware(shot):
        owners=[obj,obj.data]
        for slot in obj.material_slots:
            if slot.material:owners.extend((slot.material,slot.material.node_tree))
        for block in owners:
            data=getattr(block,'animation_data',None)
            if data and data.action:
                actions.setdefault(data.action,[]).append((block.bl_rna.identifier,block.name))
    return actions
def rebase_rig(shot):
    """1/8f格子・整数キーと非線形区間のハンドルを一緒に移す。共有アクションは1回だけ。"""
    actions=animated(shot)
    mapping=[]
    for action,owners in actions.items():
        paths=[]
        for fc in curves(action):
            assert not fc.sampled_points and not fc.modifiers
            saved=[]
            for k in fc.keyframe_points:
                old=c1.record(k)
                if k.interpolation!='LINEAR':
                    assert fc.data_path=='scale' and k.interpolation=='BEZIER',(action.name,fc.data_path,k.interpolation)
                k.co.x=old['co'][0]-N
                for side in ('left','right'):
                    if old[side+'_type']=='FREE':
                        setattr(k,'handle_'+side,(old[side][0]-N,old[side][1]))
                saved.append(old)
            fc.update()
            for k,r in zip(fc.keyframe_points,saved):
                assert list(k.co)==[r['co'][0]-N,r['co'][1]]
                for side in ('left','right'):
                    if r[side+'_type']=='FREE':
                        assert list(getattr(k,'handle_'+side))==[r[side][0]-N,r[side][1]]
            paths.append(dict(path=fc.data_path,index=fc.array_index,count=len(saved),first=saved[0]['co'][0],last=saved[-1]['co'][0]))
        action.update_tag()
        mapping.append(dict(name=action.name,owners=sorted(set(owners)),curves=paths))
    assert mapping
    return mapping
def set_time(shot,f):
    """室内終了後、カメラと実FCurveはf、波・露出・外板の可視判定はK。"""
    K=N+f
    if K<634:raise ValueError('K634以前の二層域では室内も再評価する必要あり')
    shot.office.use=False
    shot.dawn.use=True
    if bpy.context.window.view_layer!=shot.dawn:bpy.context.window.view_layer=shot.dawn
    shot.exposure.change(K)
    state=shot.build.update(shot.office,shot.dawn,K)
    water=shot.cape.channel.update(K)
    shot.bridge.grain(GLOBAL+int(f))
    shot.sc.frame_set(math.floor(f),subframe=f%1)
    return state,water
def move_clock(shot,track,controls):
    assert track['handles']==controls['sha256']==shot.patch['sha256']
    assert track['global_last']==GLOBAL and track['original']==N
    shot.put(N)
    scale=scale_slope(shot)
    camera,measured=shift_launch(shot.sc,shot.cam,track,controls)
    shot.cam=camera
    moved=rebase_rig(shot)
    for fc in curves(shot.cape.root.animation_data.action):
        if fc.data_path!='scale':continue
        b=c1.local(fc,0.,.125)[2]
        assert b.co.y==scale[fc.array_index]['value']
        assert c1.slope(b.handle_left,b.co,30)==c1.slope(b.co,b.handle_right,30)==scale[fc.array_index]['left']
    set_time(shot,0)
    return dict(camera=measured,actions=moved,scale=scale)
def inherit(sc,folder,preceding):
    """入口。前作の保存ファイルへ書き込まず、後続側の新規作業ディレクトリでのみ使う。"""
    meta=read(preceding/'handoff.json')
    assert meta['global_last_frame']==GLOBAL and meta['count']==636
    for key,digest in {**meta['inputs'],**meta['trajectory']}.items():assert sha(BASE/key)==digest,key
    for k,p in [('mp4',meta['mp4']),('end_png','frames/0636.png'),('decoded_end','decoded/0635.png'),
                ('capture','qa/capture.json'),('decode','qa/decoded.json'),('settings','settings.json')]:
        assert sha(preceding/p)==meta[k+'_sha256']
    folder.mkdir(parents=True,exist_ok=True)
    shot=Fixed(sc,folder)
    if not shot.preview:assert shot.config==meta['settings_sha256']
    assert read(folder/'registration.json')['order']==read(preceding/'registration.json')['order']
    shifted=move_clock(shot,read(preceding/'qa/track.json'),read(preceding/'qa/handles.json'))
    assert shifted['camera']['rates']==meta['actual_one_sided']
    return shot,shifted
