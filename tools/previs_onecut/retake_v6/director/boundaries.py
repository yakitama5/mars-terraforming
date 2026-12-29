"""新時計の6境界で、実際に使った撮影元をたどり旧版の接線と照合する。"""
from show import *
import continuity

def certified_field(record,source):
    # 2系統から現像する草原は、元の露光と両方の再撮影の各カメラを検査する。
    from director.valley import restore
    from grass_exit import factor
    g=record['G']
    s,f=record['scene'],record['frame']
    assert s==source['scene']and f==source['frame']and g==source['G']
    shared=record.get('overlap')or record['exposure']
    file=BASE/shared['input']
    p,metadata=restore(file.parent.parent,s,f)
    assert p==file and shared['receipt']==metadata['receipt'] and shared['input_hash']==metadata['input_hash']
    assert shared['shared']==metadata['shared']
    log=read(file.with_suffix('.json'))
    ref=read((BASE/prior()[g-1]['input']).with_suffix('.json'))
    assert log['camera']==ref['camera']
    assert log['camera']['shutter_frames']==.5 and log['camera']['shutter_position']==ref['camera']['shutter_position']
    assert (s,f)==((2,g-360)if g<=1084 else (3,g-1084))
    info=dict(original=metadata['shared'],secondary=shared['receipt'],device=shared['settings'],image=p,
            layer=shared['recipe'],weight=factor(f) if s==2 else 1.,pose_keys=len(log['camera']))
    assert info['pose_keys']>20
    if source['rendered']:
        assert s==2 and record.get('overlap')
        # こちらは同じ画角の新しい照明と同じフレームの草原を混合している。
        source=dict(source,**record['exposure'],source=record['source'])
    else:
        assert not record.get('overlap')
        assert log['source_png']==source['input_hash']
    return source,info

def certified_veil(screen,record,original):
    """煙幕の露光は同じ。再試写で短くした待ちの分だけ、原画の番号が先を行く。"""
    from director.launch import LIMIT, bank
    f=record['frame']
    g=record['G']
    assert original['scene']==screen['scene']==record['scene']==5
    assert g==original['G']==screen['original_G']==screen['G']+cut.SHIFT
    assert f==original['frame']==screen['frame']+cut.SHIFT==screen['source_frame']
    assert record['screen_G']==screen['G'] and record['screen_frame']==screen['frame']
    assert cut.LENGTHS[4]-14<=screen['frame']<=LIMIT
    assert record['prior_G']==g and record['clock']==f and record['weight']==record['camera_error']==0.
    assert record['original']==original['source']and record['first']==sha(FIRST/f'log/{g:04}.json')
    for key,value in record['exposure'].items():assert original[key]==value,key
    path=BASE/record['negative']
    assert record['negative']==original['input']and sha(path)==original['input_hash']
    assert sha(path.with_suffix('.json'))==original['receipt']
    proof=dict(physical=f,screen=screen['frame'],layer=record['source'],original=record['original'])
    if screen['frame']==LIMIT:
        assert record['transport']is None and record['source']==record['original']
    else:
        cover=record['transport']['foreground']
        ticket=read(bank(f)/f'{f:04}.json')
        assert ticket['input']['record']==original['receipt']
        assert cover['sha']==ticket['sha256']==sha(bank(f)/f'{f:04}.npy')
        assert abs(ticket['stats']['mean']-cover['mean'])<1.e-6
        proof['foreground']=cover
    return proof

def fitted_suit(trace,lunar,incoming):
    """同じ姿勢のまま背嚢を装着する前後を、両章の引き継ぎと各々照合。"""
    from union54 import verify
    prior6=lunar.with_name('masterV6_01')
    prior7=incoming.with_name('masterV6_01')
    assert lunar.name==incoming.name=='suit54B'
    result=continuity.trace_lunar(trace,prior6,prior7)
    for new,old,key in ((lunar,prior6,'handles.json'),(incoming,prior7,'entry.json'),
                        (incoming,prior7,'guard/transfer.json'),(lunar,prior6,'surface.json'),
                        (incoming,prior7,'surface.json')):
        assert sha(new/key)==sha(old/key),key
    result['departure']=continuity.tangent(lunar/'handles.json',trace['checks']['tangent'])
    result['entry']=continuity.tangent(incoming/'entry.json',trace['checks']['tangent'])
    before=read(incoming/'guard/transfer.json')['body']
    after=read(lunar/'frames/0360.json')['body']
    rig='tripo_node_01a28cb2'
    proof=read(lunar/'plss.json')
    assert proof['source']==sha(SRC/'life31/pack.py')
    assert proof['unchanged']==39377 and proof['triangles']==14112
    assert before['geometry'][rig]['geometry']==proof['original']
    assert before['geometry'][rig]['world']==proof['objects'][rig]['world']
    assert proof['objects']['PLSS | access cover and air return']['world']==proof['objects'][rig]['world']
    assert proof['original']!=proof['objects'][rig]['geometry']
    assert {**before,'geometry':{**before['geometry'],rig:proof['objects'][rig]}}==after
    for name in ('Gold visor','tripo_node_01a28cb8'):
        assert after['geometry'][name]==proof['objects'][name]
    verify.contacts()
    logs=[]
    for s,folder in ((6,lunar),(7,incoming)):
        verify.signatures(folder,s)
        tests=OUT/f'union54/scene0{s}'/verify.version
        assert sha(folder/'plss.json')==sha(tests/'plss.json')==sha(lunar/'plss.json')
        assert sha(folder/'scree.json')==sha(lunar/'scree.json')
        sand=read(OUT/'settle46/scree_check.json')
        assert all(sand[k]==v for k,v in read(folder/'scree.json').items())
        logs.append(dict(s=s,pose=sha(folder/'plss.json'),soil=sha(folder/'scree.json'),
                    contacts=sha(tests/'contacts.json'),indices=sha(tests/'protected.json')))
    result['suit']=dict(fit=proof,logs=logs,validation=sha(SRC/'union54/verify.py'),
                        transfer=sha(incoming/'guard/transfer.json'),outgoing=sha(lunar/'frames/0360.json'))
    return result

def proof(stage,index):
    root=book(stage,index)/'show'
    before=read(FIRST/'order.json')
    after=read(root/'order.json')
    assert validate(after)['count']==cut.N
    sources=selection()
    lunar=OUT/'scene06/masterV6_01'
    next_stage=OUT/'scene07/masterV6_01'
    rocket=OUT/'scene05/masterV6_01'
    results={}
    cases=0
    invalid_veil=0
    for i,b in enumerate(cut.BOUNDARIES[1:-1],1):
        trace,stamp=continuity.old_guard(i)
        changed=[]
        for r in after[b-15:b+15]:
            g=r['original_G']
            assert g-HEAD[i]==r['G']-b and sha(BASE/r['native'])==r['native_hash']
            assert sha(root/f"plates/{r['G']:04}.png")==r['source']
            row=before[g-1]
            witness=None
            if g in sources:
                version,record=sources[g]
                assert r['origin']==version and r['native_hash']==record['source']
                if r['scene']!=5:assert r['frame']==row['frame']
                if i==2:
                    assert version.startswith(('sward','dusk'))
                    row,witness=certified_field(record,row)
                elif i==5 and r['scene']==5:
                    assert version.startswith('plume')
                    witness=certified_veil(r,record,row)
                    for key in ('screen_G','screen_frame','G','prior_G','frame','original','first',
                                'weight','camera_error','clock','negative'):
                        v=record[key]
                        altered={**record,key:v+1 if isinstance(v,(int,float)) else v+'!'}
                        try:certified_veil(r,altered,row)
                        except AssertionError:invalid_veil+=1
                        else:raise ValueError((g,key,'原画と上映の対応がずれたまま通過'))
                else:
                    assert r['scene']in (6,7)
                    meta=record['exposure']
                    folder=(BASE/meta['input']).parent.parent
                    if r['scene']==6:lunar=folder
                    if r['scene']==7:next_stage=folder
                    row=dict(row,**meta,source=record['source'])
            else:assert r['native_hash']==row['source']
            detail=continuity.compare(i,row)
            if witness:detail['meadow'if i==2 else 'veil']=witness
            detail.update(screen_G=r['G'],screen_frame=r['frame'],take=r['origin'],
                     source=row['input'],receipt=row['receipt'],native=r['native_hash'])
            changed.append(detail)
            for invalid in [dict(row,G=g+1),dict(row,rendered=not row['rendered'])]:
                try:continuity.compare(i,invalid)
                except AssertionError:cases+=1
                else:raise ValueError((i,r['G'],'不正なコマを未検出'))
        assert len(changed)==30
        evidence={}
        if i==5:evidence=dict(pad=continuity.trace_rocket(trace,rocket),fixed=continuity.probe6(lunar))
        if i==6:evidence=fitted_suit(trace,lunar,next_stage)
        results[f'{i}{i+1}']=dict(G=b,original=stamp,subject=trace['subject'],primary_tangent=trace['checks']['tangent'],
            delta=trace['checks']['delta'],source_min_speed=trace['summary']['v']['low'],source_stops=trace['stopped'],
            exposures=changed,proof=evidence)
        print('C1',i,i+1,b,'照合',len(changed),flush=True)
    assert cases==360 and invalid_veil==88
    dump(root/'continuity.json',results)
    dump(root/'boundary_test.json',dict(rejected=cases,veil=invalid_veil,order=sha(root/'order.json'),continuity=sha(root/'continuity.json'),
                     original=sha(HERE/'continuity.py'),code=sha(Path(__file__))))
    serialcheck.report(root,False)

if __name__=='__main__':proof(*sys.argv[1:])
