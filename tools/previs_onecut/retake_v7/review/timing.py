"""最終の上映用MP4と、撮影時刻・圧力・露光・接触・通信の記録を照合する。"""
from pathlib import Path
import argparse
import sys
import numpy as np

import briefs

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'finish'))
import edit
import grade
import master
from edit import clk, OUT, BASE, tl
from master import FILM, watch


def sound():
    path=OUT/'sound'
    info=tl.read(path/'monitor.json')
    stems=tl.read(path/'stems.json')
    assert info['aac_offsets']==[0]*6 and info['voice_passband']>.9
    assert info['rate']==clk.RATE and info['pcm_samples']==stems['samples']==clk.sample(clk.N+1)
    assert info['truepeak_dbtp']<=-1 and info['sfx_events']==198 and stems['pcm_equal']
    assert stems['master_sha']==tl.sha(path/'master.wav')
    assert tl.sha(path/'background.wav')==stems['effect_sha']
    assert tl.sha(path/'dispatch.wav')==stems['tx_sha']
    words=info['words']
    assert [r['word'] for r in words]==list(clk.WORDS)
    assert [r['G'] for r in words]==list(clk.CALLS)
    assert words[0]['start_sample']==65*clk.RATE
    assert words[-1]['accent']==clk.sample(clk.EVENTS['ignition'])
    assert words[-1]['start_sample']<words[-1]['accent']<words[-1]['end_sample']
    assert all(x['over_db']>2 for x in words)
    data={key:info[key] for key in ['aac_offsets','pcm_samples','rate','sfx_events','cc0_sources',
                                      'truepeak_dbtp','integrated_lufs','voice','voice_passband','planting_rise_db',
                                      'planting_above190_db','planting_peak_ms']}
    data['calls']=[dict(word=w['word'],G=w['G'],start_s=w['start_sample']/clk.RATE,
                        accent_s=w['accent']/clk.RATE,over_db=round(w['over_db'],2)) for w in words]
    return data


def workshop():
    control=tl.read(OUT/'workshop/proof02/proof.json')['v6']
    proof=tl.read(grade.HAND_ROOT/'proof.json')
    for path,sha in proof['checks'].items():
        assert tl.sha(grade.HAND_ROOT/path)==sha
    v=proof[grade.HAND]
    arm=proof['arm']
    assert v['samples']==arm['arm_samples']==284 and v['min_joint_margin_deg']>0
    assert not (proof['max_collisions'] or proof['cloth']['flips'])
    assert arm['elbow_max_error_mm']<.01 and arm['independent_geometry']==133
    assert min(arm[k] for k in ('sleeve_min_mm','arm_desk_min_mm','arm_paper_min_mm'))>0
    for key in ('max_self_crossings','max_body_crossings','max_finger_crossings'):
        assert v[key]==0
    wrist={k:row['Hand']['peak'] for k,row in proof['turn_144_152'].items()}
    assert wrist[grade.HAND]<wrist[edit.WORKSHOP]
    assert 0<=v['support']['Index']['min_mm']<=v['support']['Index']['max_mm']<.5
    return dict(take=grade.HAND,frames=[1429,1561],times=v['samples'],
                control_self=control['max_self_crossings'],self=v['max_self_crossings'],
                body=v['max_body_crossings'],fingers=v['max_finger_crossings'],
                wrist_deg_per_frame=wrist,elbow_error_mm=arm['elbow_max_error_mm'],
                paper_clearance_mm=arm['arm_paper_min_mm'],desk_clearance_mm=arm['arm_desk_min_mm'],
                support_mm={k:v['support'][k] for k in ('Thumb','Index')})


def soil():
    folder=OUT/'lunar/scene06'/edit.LUNAR
    pole=tl.read(folder/'contact.json')
    safe=tl.read(folder/'clearance.json')
    rail=tl.read(folder/'rail.json')
    macro=tl.read(folder/'qc/qc.json')
    assert pole['open_gap_mm']>0>pole['close_gap_mm']
    assert abs(pole['first_contact']-pole['first_frame'])<1.e-5
    assert pole['first_frame']+clk.HEAD[5]==clk.EVENTS['planting']
    assert rail['width_m']<.1 and safe['separation_mm']>safe['guard_mm']
    assert macro['tip_first_in_view']<pole['first_frame']
    return dict(base=edit.LUNAR,after_contact=[grade.PULL,grade.ORBIT],
             field_mm=1000*rail['width_m'],shadow_gap_mm=safe['separation_mm'],
             tip_G=clk.HEAD[5]+macro['tip_first_in_view'],contact=clk.HEAD[5]+pole['first_contact'],
             impact_samples=clk.sample(clk.EVENTS['planting']),gap_mm=[pole['open_gap_mm'],pole['close_gap_mm']])


def sand():
    folder=OUT/'lunar/scene06'/grade.PULL
    trial=tl.read(folder/'qc/sensitivity.json')
    assert not trial['trial'] and trial['take']==grade.PULL
    profiles=trial['profiles']
    assert [r['F'] for r in profiles]==list(range(97,179))
    for item in profiles:
        f=item['F']
        points=tl.read(folder/f'response/{f:04}.json')
        assert item['curve']==points['profile'] and points['shutter']==.5 and points['frame']==f
        if f>110:
            assert all(y==1 for x,y in item['curve'])
    checks=trial['pairs']
    assert [r['F'] for r in checks]==[98,100,102,105,108]
    for pair in checks:
        for key,sub in [('weighted',grade.PULL),('uniform',trial['control'])]:
            stem=folder.parent/sub
            frame=edit.file_code(pair['F'])
            assert tl.sha(stem/'nodust'/frame)==pair[key]['control']
            assert tl.sha(stem/'frames'/frame)==pair[key]['sha']
        assert pair['uniform']['repeat_mae']<.2
    def stats(size):
        def summary(name):
            sample=[p[name][size] for p in checks]
            return {k:float(np.mean([p[k] for p in sample])) for k in ('high_rms','pixels_over_12','tail')}
        return dict(before=summary('uniform'),after=summary('weighted'))
    records={size:stats(size) for size in ('native','mobile')}
    for size in records.values():
        assert size['before']['high_rms']<size['after']['high_rms']
    shots=tl.read(folder/'frames/0100.json')['body']['dust']
    return dict(pairs_G=[r['G'] for r in checks],min_equivalent_deg=min(r['equivalent_deg'] for r in profiles),
                particles_F100=sum(pair[0] for pair in shots['count']),**records)


def lunar_sequence(rows):
    data=soil()
    choices=sorted(v for v in (grade.SLIDE,grade.PULL,grade.ORBIT) if v)
    if not choices:
        return data
    folder=OUT/'lunar/scene06'/('Review_'+'_'.join(choices))/'qc'
    result=tl.read(folder/'qc.json')
    seq=tl.read(folder/'frames.json')
    assert result['frames']==result['unique_png']==len(seq)==360 and not result['test']
    for item in seq:
        f,g=item['F'],item['G']
        assert g==clk.HEAD[5]+f
        root=OUT/'lunar/scene06'/item['source']
        name=edit.file_code(f)
        assert item['sha256']==tl.sha(root/'frames'/name)
        if g<=2285:
            assert rows[g-1]['smoke_only']
        elif item['source']!=edit.LUNAR:
            selected=grade.index(grade.TABLE[g])[g]
            card=rows[g-1]
            assert card.get('underlay',card['take'])==selected['take']==item['source']
            assert selected['input_sha']==item['sha256'] and selected['sha256']==card['negative_sha']
    if grade.SLIDE:
        trail=result['slide']
        assert 3.0<=trail['travel_mm']<=4. and 35.<trail['projected_px']<56.
        assert 0.<trail['at_f29_px_per_frame']<=trail['peak_px_per_frame']<=1.5
        assert trail['separation_mm']>4. and trail['end_frame']<data['tip_G']-2280
        assert trail['rotation_error']<1.e-5 and trail['focus_error']<1.e-5
        assert abs(trail['contact_frame']-94)<1.e-5
        data.update(slide=trail,shadow_gap_mm=trail['separation_mm'])
    assert result['gold']['minimum_image_margin_px']>0.
    assert result['shadow']['first_entry']>94 and result['first_shadow_over_04pct']>94
    assert abs(result['contact']['first_contact']-94)<1.e-5
    assert result['handoff']['gear_matched'] and not any(result['handoff']['next_delta'].values())
    data.update(shots=result['shots'],max_speed_mps=result['camera']['max_speed_mps'],
                shadow_enter_G=2280+result['shadow']['first_entry'],gold_overlap=result['gold_common'],
                gold=result['gold'],handoff=result['handoff']['raw_mae'],joins=result['joins'])
    if grade.PULL=='Retreat02':
        data['ejecta']=sand()
    return data


def attenuation(info,data):
    # 時刻と減衰を合成後の画から引き直す。中央下部と全体は別の曲線で効く。
    rows=info['profile']
    g=np.array([r['G'] for r in rows])
    f=g-clk.HEAD[4]
    assert list(g)==list(range(2235,2281))
    frames=[r['G'] for r in data if r['G']<=2277]
    alpha=np.array([r['mean'] for r in data[:len(frames)]])
    base=np.maximum.accumulate([r['bottom'] for r in data[:len(frames)]])
    rise=np.clip((f-314.)/34.,0.,1.)
    phase=.43*np.interp(g,frames,base)+.39*np.interp(g,frames,alpha)+.18*rise
    hz=20500.*(73./20500.)**phase
    mix=.42*np.interp(g-1.5,frames,alpha)+.58*rise
    db=np.cos(.5*np.pi*mix)**1.95
    assert max(abs(hz-[r['hz'] for r in rows]))<=.00501
    assert max(abs(db-[r['gain'] for r in rows]))<=.000000051
    return [r for r in rows if r['G'] in (2253,2257,2262,2267,2278,2280)]


def steam(folder,rows):
    info=tl.read(OUT/'sound/attenuation.json')
    assert info['smoke']==grade.STEAM
    data=[]
    channel_span=[]
    motion=[]
    last=None
    for f in range(edit.START+1,edit.CLEAR):
        g=clk.HEAD[4]+f
        tag=grade.STEAM
        layer,card=grade.sidelight.verify(tag,f)
        assert rows[g-1]['take']==tag and rows[g-1]['steam']==card['sha256']
        if f<edit.COVER:
            flags=tl.read(OUT/f'pad/{edit.FLIGHT}/prints/{f:04}.json')
            assert flags['atmosphere']['embers']['count']==0 and flags['scatter']==0
        blank=edit.COVER<=f<=edit.INSIDE
        if blank:
            # 両側の映像を一切使わず煙の放射・透過だけで再合成し、実際のマスターへの入力と比較。
            plate=edit.silver.compose(None,layer,f)
            assert rows[g-1]['smoke_only'] and card['minimum']>.998
            assert np.array_equal(plate,tl.get(folder/'plates'/edit.file_code(g)))
            final=tl.get(folder/'decoded'/edit.file_code(g))
            assert watch.digest(final.tobytes())==rows[g-1]['rgb']
            channel_span.append(int(np.ptp(final.astype('i2'),axis=2).max()))
        if f>edit.INSIDE and grade.SLIDE:
            # 接写を含む23枚も煙を一度だけ重ねたことを、撮影直後の月面から検証する。
            local=g-clk.HEAD[5]
            raw=tl.get(OUT/'lunar/scene06'/grade.SLIDE/'frames'/edit.file_code(local))
            ground,_=edit.lunar(raw,local)
            output=edit.silver.compose(ground,layer,f) if card['mean']>0. else ground
            result=grade.response.transform(output,g)
            assert np.array_equal(result,tl.get(folder/'plates'/edit.file_code(g))),g
        if g==2257:
            deck=float(layer[582:616,580:775,3].mean())
            assert deck>.97
        if 2278<=g<=2289:
            frame=tl.get(folder/'decoded'/edit.file_code(g))[:,:,1].astype('i2')
            if last is not None:
                motion.append(float(np.abs(frame-last).mean()))
            last=frame
        data.append(dict(G=g,mean=card['mean'],low=card['minimum'],bottom=card['bottom'],
                         only=blank,source=tag))
    complete=[r for r in data if r['only']]
    assert [r['G'] for r in complete]==list(range(2278,2286))
    assert len(set(rows[g-1]['luma'] for g in range(2278,2286)))==8
    opacity=np.array([r['mean']for r in data])
    assert np.min(np.diff(opacity[:39]))>-.00035
    assert np.max(np.diff(opacity[47:]))<.001
    assert min(motion)>4.
    return dict(take=grade.STEAM,ring_opacity=deck,drift_min=min(motion),
                audio=attenuation(info,data),start=next(x['G']for x in data if x['mean']>.005),
               half=next(x['G']for x in data if x['mean']>=.5),full=[r['G']for r in complete],
               opacity_min=min(r['low'] for r in complete),color_span_decoded=channel_span,
               clear=clk.HEAD[4]+edit.CLEAR,curve=data)


def reflection(take):
    """同じ噴流・圧力で照り返しだけを変えた2枚から、金物と水への光の到達を測る。"""
    result=[]
    for f in range(121,131):
        g=f+clk.HEAD[4]
        card=tl.read(OUT/f'prints/{take}/log/{g:04}.json')
        current=OUT/'pad'/grade.FLASH/'prints'/edit.file_code(f)
        control=OUT/'pad'/edit.FLIGHT/'prints'/edit.file_code(f)
        assert card['take']==grade.FLASH
        assert tl.sha(current)==card['negative_sha'] and tl.sha(control)==card['origin_sha']
        region=np.s_[355:567,290:805]
        diff=tl.get(current)[region].astype('i2')-tl.get(control)[region]
        warm=diff[:,:,2]-diff[:,:,0]
        result.append(dict(G=g,area=int(np.sum(warm>10)),delta=float(np.mean(warm))))
    assert result[0]['area']>10000 and result[-1]['area']==0
    peak=max(result,key=lambda r:r['delta'])
    assert 1<=peak['G']-clk.EVENTS['ignition']<=3
    return dict(first=result[0],strongest=peak,last=result[-1])


def pad(take):
    report=tl.read(OUT/f'pad/{edit.FLIGHT}/audit.json')
    measured=tl.read(OUT/f'review/{take}/frost.json')
    assert not report['preview'] and report['rendered']==249
    assert report['range_deg'][1]<19. and report['min_radius_m']>25
    assert report['secondary_light_stopped']<=2238
    acts=report['frames']
    assert [r['F'] for r in acts]==list(range(96,345))
    ignition=next(r for r in acts if r['pressure']>0)
    rise=next(r for r in acts if r['altitude']>0)
    full=next(r for r in acts if r['pressure']==1.)
    assert ignition['G']==clk.EVENTS['ignition']+1 and rise['G']==clk.EVENTS['release']+1
    assert full['G']==clk.EVENTS['full']
    cryo=measured['focus']
    assert cryo['G']==2221 and cryo['v6_G']==2176
    descent=next(r for r in measured['tracks'] if r['sim']==cryo['sim'])
    return dict(take=edit.FLIGHT,light=grade.FLASH,reflected=reflection(take),pressure_first_G=ignition['G'],pressure_full_G=full['G'],
                rise_first_G=rise['G'],elevation_degrees=report['range_deg'],radius_min_m=report['min_radius_m'],
                v6_max_degrees=report['previous_high_deg'],secondary_stopped_G=report['secondary_light_stopped'],
                at_74s=dict(previous=report['previous'],current=report['new']),same_camera=cryo,tracks=descent)


def run(take):
    home=OUT/'prints'/take
    review=OUT/'review'/take
    rows=tl.read(home/'frames.json')
    probe=tl.read(home/'qc.json')
    encoded=tl.read(home/'encoded.json')
    packet=tl.read(home/'clockcheck.json')
    color=tl.read(home/'color.json')
    ref=tl.read(review/'contact.json')
    speech=tl.read(OUT/'sound/monitor.json')
    assert tl.sha(home/FILM)==probe['film']==encoded['sha256']==ref['film']==packet['sha256']
    assert speech['loudness_source']==FILM and speech==encoded['monitor']
    speed=tl.read(review/'speed-film.json')
    assert speed['drop_dup']==0 and speed['frames']==clk.N and speed['sha256']==encoded['sha256']
    assert probe['frames']==tl.sha(home/'frames.json')
    assert packet['ok'] and len(rows)==clk.N and len(probe['boundaries'])==6
    for key,n in [('video',clk.N),('audio',clk.sample(clk.N+1))]:
        r=packet['checks'][key]
        assert r['ok'] and r['decoded']==r['required']==n and r['padding']==r['error_count']==0
    assert packet['diagnosis']['audio']['drift_samples']=='0'
    for key in ('yuv','luma','rgb','source'):
        assert len({r[key] for r in rows})==clk.N
    for row,expected in zip(rows,clk.sequence(),strict=True):
        assert all(row[k]==v for k,v in expected.items()) and row['psnr']>=40
    events={k:dict(G=g,sec=round((g-1)/clk.FPS,6),samples=clk.sample(g))for k,g in clk.EVENTS.items()}
    tracking=tl.read(review/'cadence.json')
    assert tracking['film']==probe['film'] and tracking['chart']==ref['pages']['Cadence']
    assert tracking['result']['total']==clk.N-2 and tracking['baseline']['total']==3456-2
    stitch=tl.read(review/'stitch.json')
    assert stitch['film']==probe['film'] and stitch['chart']==ref['pages']['Stitch']
    assert stitch['baseline']==ref['baseline'] and len(stitch['v6'])==len(stitch['v7'])==164
    assert all(a['G']==clk.v6(b['G']) and b['G']==2280+f and a['F']==b['F']==f
               for f,(a,b) in enumerate(zip(stitch['v6'],stitch['v7']),180))
    changes=[dict(gate=k+1,near=[round(r['mafd'],4) for r in rows[k-2:k+3]])for k in clk.HEAD[1:-1]]
    data=dict(movie=encoded['sha256'],seconds=len(rows)/clk.FPS,count=len(rows),
              unique_yuv=len({r['yuv'] for r in rows}),unique_luma=len({r['luma']for r in rows}),
              psnr_min=min(r['psnr']for r in rows),video_rate=30,zero_drift=True,alerts=probe['alerts'],
              motion=tracking['result'],color=color,events=events,chapters=changes,sound=sound(),hand=workshop(),flight=pad(take),
              vapour=steam(home,rows),moon=lunar_sequence(rows),emblem=stitch['summary'],realtime_s=speed['seconds'])
    tl.dump(review/'timing.json',data)
    tl.dump(review/'brief.json',dict(data,vapour={k:v for k,v in data['vapour'].items() if k!='curve'}))
    briefs.save(review,data)
    print('通し時計照合',len(rows),speech['pcm_samples'],len(data['alerts']),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('take')
    x=p.parse_args()
    assert x.take.isidentifier()
    run(x.take)
