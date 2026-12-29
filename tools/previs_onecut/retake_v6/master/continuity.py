"""6境界の両側接線、実露光との同一性、煙幕の主光路と独立した月面の固定光路を確認。"""
from timeline import *
import numpy as np
from gates import book
from roll import class_name,select

CHECKS=PREV/'C/01'
FIELDS=('camera_world','lens_mm','sensor_mm','focus_m','fstop','dof_enabled','exposure_ev','fov_x_rad',
        'position_m','rotation_quaternion_wxyz','shift','clip_m','shutter_frames','shutter_position','view_transform','look')

def old_guard(i):
    seq=f'{i}{i+1}'
    trace=CHECKS/seq/'motion.json'
    old=read(CHECKS/'continuity.json')[seq]
    assert sha(trace)==old['source']
    t=read(trace)
    assert all(sha(BASE/k)==h for k,h in t['inputs'].items())
    assert t['G']==OLD[i]and t['stopped']==0 and t['minimum_dot']>0
    assert len(t['series']['t'])==241 and not any(t['checks']['delta'].values())
    assert not any(old['c1'].values())and old['stops']==0
    assert np.array_equal(t['series']['t'],np.arange(-120,121)/8)
    return t,old['source']

def tangent(p,other):
    a=read(p)
    post=a['post']if 'post'in a else a
    assert post['rates']['left']==post['rates']['right']==other and not any(post['delta'].values())
    tested=[]
    for tag,c in post['channels'].items():
        pt=next(k for k in c['keys'] if k['co'][0]==a.get('frame',0.))
        x,y=pt['co']
        if tag in ('clip_start[0]','clip_end[0]')and pt['interpolation']=='LINEAR':
            # S7の固定クリップだけは線形キーを使う。実際の前後のキーを読み、それぞれ差分ゼロを確認。
            j=c['keys'].index(pt)
            assert 0<j<len(c['keys'])-1
            prior,after=c['keys'][j-1],c['keys'][j+1]
            assert prior['interpolation']=='LINEAR'and prior['co'][0]<x<after['co'][0]
            assert prior['co'][1]==y==after['co'][1]and c['left']==c['right']==0.
            tested.append(tag)
            continue
        assert pt['interpolation']=='BEZIER' and pt['left_type']==pt['right_type']=='FREE'
        sl=[30.*(z[1]-y)/(z[0]-x)for z in (pt['left'],pt['right'])]
        assert sl[0]==sl[1]==c['left']==c['right'],(tag,sl,c['left'],c['right'])
        tested.append(tag)
    assert len([key for key in tested if not key.startswith('clip_')])>=10
    return dict(file=p,sha256=sha(p),channels=tested,rates=other)

def datum(root):
    if not (root/'datum.json').exists():return np.zeros(3)
    state=read(root/'datum.json')
    d=np.array(state['meters'])
    assert abs(np.linalg.norm(d)-45.31)<.0001 and d[2]==0.
    a,b=[np.array(state[k])for k in ['current','source']]
    a[:3,3]-=d
    assert np.max(np.abs(a-b))<1e-4
    return d

def align(cam,origin):
    # 原点を1回平行移動する。座標ごとの再推定、回転、倍率、レンズ変更はしない。
    m=np.array(cam['camera_world'])
    m[:3,3]-=origin
    return dict(cam,camera_world=m.tolist(),position_m=(np.array(cam['position_m'])-origin).tolist())

def trace_rocket(traces,root):
    series=traces['series']
    evidence=tangent(root/'outgoing.json',traces['checks']['tangent'])
    raw=read(root/'keys.json')
    t=np.arange(-120,121)/8
    def channel(k):return np.array([dict(raw[k])[ascent.END+f]for f in t])
    p=np.array([channel(f'location[{i}]')for i in range(3)]).T
    q=np.array([channel(f'rotation_quaternion[{i}]')for i in range(4)]).T
    ref=np.array(series['p'])
    refq=np.array(series['q'])
    mask=t>=-8
    shift=datum(root)
    distance=np.linalg.norm((p-shift)-ref,axis=1)
    qd=np.minimum(np.linalg.norm(q-refq,axis=1),np.linalg.norm(q+refq,axis=1))
    assert np.max(distance[mask])<1e-4 and np.max(qd[mask])<1e-5
    v=np.diff(p,axis=0)*240
    speed=np.linalg.norm(v,axis=1)
    assert speed.min()>0 and np.min((v[1:]*v[:-1]).sum(1))>0
    evidence.update(key_log=sha(root/'keys.json'),camera_samples=len(t),shared_datum_m=shift.tolist(),
        lead_old_max_m=float(distance[~mask].max()),shared_max_m=float(distance[mask].max()),
        quaternion_residual=float(qd[mask].max()),minimum_translation_m_s=float(speed.min()),
        velocity_path=np.c_[t[:-1],speed].tolist())
    return evidence

def probe6(lunar):
    rec=read(lunar/'fixed.json')
    results={}
    for key,value in rec.items():
        if key not in ('720','480'):continue
        assert value['max_mm']==value['max_px']==0. and value['count']==885 and len(value['probes'])==9
        assert np.array_equal(value['measures'],np.column_stack((np.arange(-130,755)/8,np.zeros((885,2)))))
        results[key]=dict(max_mm=value['max_mm'],max_px=value['max_px'],samples=value['count'],targets=len(value['probes']))
    assert set(results)=={'720','480'},results
    return results

def trace_lunar(trace,lunar,next_stage,legacy_chart=False):
    outgoing=tangent(lunar/'handles.json',trace['checks']['tangent'])
    incoming=tangent(next_stage/'entry.json',trace['checks']['tangent'])
    transfer=read(next_stage/'guard/transfer.json')
    assert transfer['samples']==257
    assert transfer['rate']['rates']['left']==outgoing['rates']
    assert transfer['body']==read(lunar/'frames/0360.json')['body']
    if legacy_chart:
        # 第1回の色見本だけが衣装の置換数を保存しない旧スキーマ。実値が0で他は同一。
        assert (lunar.name,next_stage.name)==('sand03','exchange03')
        visual=read(next_stage/'surface.json')
        assert visual['cloth']['tailoring'].pop('replaced')==0
        assert read(lunar/'surface.json')==visual
    else:assert sha(lunar/'surface.json')==sha(next_stage/'surface.json')
    return dict(departure=outgoing,entry=incoming,transfer=sha(next_stage/'guard/transfer.json'),
                positions=257,body=True,materials=sha(lunar/'surface.json'),legacy_chart=legacy_chart,
                resumed_materials=sha(next_stage/'surface.json'))

def compare(i,row):
    f,s=row['frame'],row['scene']
    g=OLD[i]+row['G']-HEAD[i]
    target=prior()[g-1]
    assert row['G']==number(s,f) and target['scene']==s
    assert HEAD[i]-14<=row['G']<=HEAD[i]+15 and s in (i,i+1)
    scheduled = read(HERE/'shots.json').get(str(s))
    first,last = scheduled['range'] if scheduled else (0,0)
    assert row['rendered'] is (first<=f<=last),(i,row['G'],s,f)
    if i==2 and s==2:
        assert (first,last)==(371,721) and f in range(710,725)
        assert row['rendered'] is (row['G']<=1081)
    path=BASE/row['input']
    assert sha(path)==row['input_hash']
    if not row['rendered']:
        assert row['input_hash']==target['source']
        return dict(G=row['G'],old=g,scene=s,frame=f,method='verified_plate')
    assert s in (2,4,5,6,7)
    r=read(path.with_suffix('.json'))
    ref=read((BASE/target['input']).with_suffix('.json'))
    if s==2:
        # 草原の終わりには今回植え直した草の新規露光が12枚ある。
        # v5の同じ光路と照明の受け渡しを、実露光時刻とともに確認する。
        from grass_exit import comply
        assert i==2 and 710<=f<=721 and row['G']==g==number(2,f)
        assert r['frame']==f and r['source']==r['actual_frame']==ref['frame']==f+32
        assert row['receipt']==sha(path.with_suffix('.json')) and row['input_hash']==r['sha256']
        assert row['lighting_overlap']==comply(f,path)
        assert all(r['camera'][k]==ref['camera'][k] for k in FIELDS)
    if s==4:
        assert i==4 and r['output_frame']==f and r['frame']==ref['frame']==f+87
    if s==7:
        a,b=[k['state']['view']['camera']for k in (r,ref)]
    else:a,b=r['camera'],ref['camera']
    shared=(s!=5 or f>=741)
    if s==5 and i==5:
        offset=datum(path.parents[1])
        a=align(a,offset)
        # 終端の煙の親とカメラを別々に照合し、相対変換を合成して確認。
        front,previous=(np.array(u['vfx']['front']['reference'])for u in (r,ref))
        front[:3,3]-=offset
        assert np.max(np.abs(front-previous))<.0001
        if shared:
            assert np.max(np.abs(np.linalg.inv(front)@a['camera_world']-np.linalg.inv(previous)@b['camera_world']))<.0001
    differences={k:(0. if a[k]==b[k]else float(np.max(np.abs(np.subtract(a[k],b[k]))))) for k in FIELDS}
    if shared:assert max(differences.values())<1e-4,(i,row['G'],differences)
    return dict(G=row['G'],old=g,scene=s,frame=f,method='same_pose'if shared else 'new_rail',diff=differences)

def test(stage,index):
    dest=book(stage,index)
    orders=read(dest/'order.json')
    roots={s:OUT/f'scene{s:02}'/class_name(s,stage,num)for s,num,a,b in select(stage,index)}
    results={}
    for i,b in enumerate(HEAD[1:-1],1):
        trace,stamp=old_guard(i)
        evidence={}
        if i==5:evidence=dict(pad=trace_rocket(trace,roots[5]),fixed=probe6(roots[6]))
        if i==6:evidence=trace_lunar(trace,roots[6],roots[7])
        sources=[compare(i,r) for r in orders[b-15:b+15]]
        assert len(sources)==30
        results[f'{i}{i+1}']=dict(G=b,original=stamp,subject=trace['subject'],primary_tangent=trace['checks']['tangent'],
            delta=trace['checks']['delta'],source_min_speed=trace['summary']['v']['low'],source_stops=trace['stopped'],
            exposures=sources,proof=evidence)
        print('VERIFIED C1',i,i+1,b,flush=True)
    dump(dest/'continuity.json',results)

if __name__=='__main__':test(*sys.argv[1:])
