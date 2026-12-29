"""本番の時刻・光路・演技と試写の差、従来の静止、全手指を同じ時刻で比較する。"""
from cache04 import FINAL,PREVIEW,verify_preview
from screen04 import *
def lineage(take):
    qa=take/'qa'
    cfg=read(take/'settings.json')
    assert not cfg['preview']
    vote=verify_preview()
    reference=read(STILL/'qa/capture.json')['files']
    origin=read(take/'reuse.json')
    log=take/'fixed04.log'
    with log.open('rb')as file:
        assert hashlib.sha256(file.read(origin['prefix_bytes'])).hexdigest()==origin['prefix_sha']
    records=[]
    probes={}
    for name,row in read(qa/'entry_capture.json')['files'].items():
        f=row['frame']
        raw=read((take/name).with_suffix('.json'))
        assert raw['samples']==32 and raw['min_samples']==8 and abs(raw['threshold']-.031)<1.e-6
        assert raw['device']=='GPU'and raw['oidn_gpu'] and raw['registration']==sha(STILL/'registration.json')
        assert row['oidn'] and all(len(lines)==(2 if 17<=f<=56 or 575<=f<=633 else 1)for lines in row['gpu'].values())
        assert all(t in raw['camera']for t in ('shutter_position','shutter_frames'))
        if row['group']!='frames':continue
        cache=name in origin['files']
        if cache:
            assert all(origin['files'][name][k]==v for k,v in row.items())
        if f in origin['unregistered_reshoot']:
            assert row['sha']==raw['sha256']
            a,b=image(STILL,f),image(take,f)
            control=stats(a,b)
            control['region']=float(tiles(abs(y(a)-y(b))).max())
            control['before']=reference[name]['sha']
            control['after']=row['sha']
            probes[f]=control
        records.append(dict(f=f,cached=cache,origin=STILL.name if cache else take.name,
            log=origin['source_log']if cache else sha(log),sha256=row['sha'],metadata=row['metadata'],seconds=row['seconds'],
            aperture=raw['path'],passes=len(row['gpu']['Path tracing on:'])))
    records.sort(key=lambda x:x['f'])
    assert [r['f']for r in records]==list(range(637))
    assert len(probes)==51
    def group(cached):
        rows=[r for r in records if r['f']>0 and r['cached']==cached]
        return dict(count=len(rows),total=sum(r['seconds']for r in rows),mean=float(np.mean([r['seconds']for r in rows])))
    out=dict(cached=group(True),fresh=group(False),preview=vote['validation_sha256'],separate=probes,records=records,
        reshoot_max=max((r['mae'],f)for f,r in probes.items()),passes=sum(r['passes']for r in records[1:]))
    dump(qa/'lineage.json',out)
    print('SOURCES',out['cached'],out['fresh'],out['reshoot_max'],out['passes'],flush=True)
def angles(take):
    qa=take/'qa'
    rates=np.load(HAND/'rates.npz')
    spec=read(HAND/'complete_spec.json')
    result=read(HAND/'result.json')
    f=rates['f']
    assert len(f)==6401 and np.array_equal(f,spec['times'])
    settings=read(take/'settings.json')
    for key,p in [('mesh_source','animated.blend'),('source','complete.jsonl'),('spec','complete_spec.json')]:
        path=HAND/p
        expect=spec[key]if key=='mesh_source'else result[key]
        assert expect==sha(path)==settings['inputs'][str(path.relative_to(BASE))]
    source=gesture04.samples()
    assert not any(z['issues']for z in source)
    times=[87,115,130,136,145,157,164,168,174,176,179,182,186,191,193,194,195,196,197,198,199,200,205,207,215,230,
        250,269,270,289,293,294,307,307.5,308,311,312.5,313,316,345,381,411,438,450,490,494]
    all_bones={}
    for name,base in result['angles'].items():
        measured=rates[name+'_local_deg']
        lo,hi=base['limit']
        slack=np.minimum(np.subtract(measured,lo),np.subtract(hi,measured))
        assert np.isfinite(measured).all() and np.min(slack)>0
        assert np.allclose(measured,np.array([r['angles'][name] for r in source]),rtol=0,atol=1.e-5)
        all_bones[name]=dict(limit=[lo,hi],margin_deg=span(slack.min(axis=1),f),axes=base['axes'],
            speed_deg_s=span(norm(rates[name+'_velocity_deg_s']),f),acceleration_deg_s2=span(norm(rates[name+'_accel_deg_s2']),f))
    assert len(all_bones)==32
    probes={z['f']:z['mesh']for z in read(qa/'poses.json')['rows']if z['mesh']}
    assert set(range(130,211))<=set(probes)
    checks=[]
    for t in times:
        i=np.flatnonzero(f==t)[0]
        r=source[i]
        checks.append(dict(f=t,recorded=t%1==0,probed=probes.get(t),tip=r['tip'],wrist=r['wrist'],
            gaps_mm={k:r['d'].get(k)for k in ['LLimb/ruler','RIndex/pencil','RThumb/pencil','RMid/pencil','LIndex/face']},
            paper_pencil=r['floor'].get('paper/pencil'),angles=r['angles'],
            omega={s:rates[s+'_wrist_world_rad_s'][i].tolist()for s in 'LR'},
            alpha={s:rates[s+'_wrist_world_rad_s2'][i].tolist()for s in 'LR'}))
    refs={str(p.relative_to(BASE)):sha(p)for p in [HAND/x for x in ('animated.blend','complete.jsonl','complete_spec.json',
         'original.json','animated.json','rates.npz','tip.json','skin.json','result.json','gaze.json','projected.json')]}
    for p in ['wrist_L','wrist_R','pads_L','pads_R','axes','hold','line']:
        shutil.copyfile(HAND/(p+'.png'),qa/(p+'.png'))
    dump(qa/'angles.json',dict(rig=settings['armature'],sources=refs,settings=sha(take/'settings.json'),probe_count=len(probes),
        mesh_max_mm=max(max(p.values())for p in probes.values()),count=len(f),times=checks,bones=all_bones,wrist=result['wrist'],
        contacts_mm=result['contacts_mm'],stroke=result['stroke_mm'],grip=result['grip'],legacy=result['legacy']))
    print('ANGLES',len(f),len(all_bones),len(probes),flush=True)
def forecast(take):
    qa=take/'qa'
    raw=read(take/'settings.json')
    trial=read(PREVIEW/'settings.json')
    assert {k for k in raw if raw[k]!=trial.get(k)}=={'pixel','preview','atmosphere','resolution'}
    assert read(take/'registration.json')['order']==read(PREVIEW/'registration.json')['order']
    target=read(PREVIEW/'qa/decoded.json')
    group=[]
    cards=[]
    times={1,16,17,27,34,56,57,74,87,100,115,130,145,164,168,176,182,186,191,195,196,197,198,205,215,230,250,269,270,
       289,293,294,307,308,311,313,316,345,381,411,438,450,490,494,495,510,511,520,530,559,570,574,575,585,600,610,620,
       629,630,631,632,633,634,635,636}
    for f in range(1,END+1):
        a,b=[read(root/f'frames/{f:04}.json')for root in (PREVIEW,take)]
        err=check_pose(a['camera'],b['camera'],f)
        for key in ('lights','grain','room','sky','sea','channel','launch','path','bounces','clamp','volume_rate','volume_steps','texture_limit'):
            assert a[key]==b[key],(f,key)
        row=dict(frame=f,delta=err)
        for k in ('frames','decoded'):
            x=image(PREVIEW,f,k)
            z=image(take,f,k)
            if k=='frames':assert sha(PREVIEW/f'frames/{f:04}.png')==a['sha256']
            else:assert hashlib.sha256(x.tobytes()).hexdigest()==target[f-1]['rgb_sha256']
            v=z.resize(x.size,Image.Resampling.LANCZOS)
            row[k]=stats(v,x)
        if f in times:
            cards.extend([(f'480p   F{f}',x),(f'720p   F{f}',z),(f'abs x6    F{f}',delta_image(x,v,6))])
            if len(cards)==15 or f==END:
                sheet(qa/f'preview_to_final_{f:04}.png','復号同士　試写、本番、試写解像度での差の6倍',cards,3,(565,318))
                cards=[]
        group.append(row)
    summary={k:dict(mean=float(np.mean([r[k]['y_mae']for r in group])),peak=max((r[k]['y_mae'],r['frame'])for r in group))for k in ('frames','decoded')}
    dump(qa/'trial.json',dict(preview=sha(PREVIEW/'movie.json'),registration=sha(PREVIEW/'registration.json'),rows=group,summary=summary,
        camera=np.max([r['delta']for r in group],axis=0).tolist()))
    print('PREVIEW',summary,flush=True)
if __name__=='__main__':
    lineage(FINAL)
    angles(FINAL)
    forecast(FINAL)
