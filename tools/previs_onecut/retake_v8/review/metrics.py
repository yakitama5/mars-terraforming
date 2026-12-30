"""比較用の検査票。上映以外のファイル名や制作側の採否を含めず、測定値だけを出す。"""
from itertools import groupby
import json
import re
import sys

from boards import OUT,clk,tl,PRIOR_CUTS,FILM,OLD_FILM,EXPECTED
from media import PREVIEW,PAIR

SECTIONS = (('prior',3200),('main',clk.N),('light',clk.N),('pair',clk.N))


def summary(folder,review):
    report = tl.read(folder/'qc.json')
    frames = tl.read(folder/'frames.json')
    audit = tl.read(review/'extract/log.json')
    pages = tl.read(review/'boards.json')
    hashes = {7:EXPECTED,8:tl.sha(folder/FILM)}
    assert hashes[8]==report['film']==tl.read(folder/'encoded.json')['sha256']
    assert pages['movies']=={str(k):v for k,v in hashes.items()}
    assert pages['reviewed']=={'7':3200,'8':clk.N}
    assert report['frames']==tl.sha(folder/'frames.json')
    assert audit['inspection']['frames']==clk.N and audit['inspection']['audio_samples']==clk.N*1600
    assert len(audit['frames'])==len({r['sha256'] for r in audit['frames']})==clk.N
    counts = {k:len({r[k] for r in frames}) for k in ('source','yuv','luma','rgb')}
    assert min(counts.values())==max(counts.values())==clk.N
    position = tl.read(folder/'registration.json')['minimum']
    live = {}
    for (name,n),movie in zip(SECTIONS,[OLD_FILM,folder/FILM,folder/PREVIEW,folder/PAIR],strict=True):
        result = tl.read(folder/(movie.stem+'.play.json'))
        assert result['sha256']==tl.sha(movie) and result['frames']==n and not result['drop_dup']
        live[name] = dict(frames=n,seconds=round(result['seconds'],3),dropped_or_duplicated=result['drop_dup'])
        if name!='prior':
            rec = tl.read(movie.with_suffix('.pts.json'))
            assert rec['ok'] and rec['sha256']==result['sha256']
            for stream,total in (('video',n),('audio',1600*n)):
                check = rec['checks'][stream]
                assert check['decoded']==check['required']==total and check['error_count']==0
                live[name][stream] = dict(decoded=total,pts_errors=check['error_count'])
    audio = tl.read(OUT/'sound/meter.json')
    assert audio['source']==FILM and audio['samples']==clk.N*1600
    return dict(movies=hashes,fps=30,hz=48000,samples_per_frame=1600,decoded=live,
                distinct=counts,psnr_min_db=report['details']['psnr']['low'],
                psnr_median_db=report['details']['psnr']['percentiles'][2],
                side_by_side_and_light_min_db=position,
                edges=[dict(first=e['first'],ratio=round(e['ratio'],4)) for e in report['boundaries']],
                alerts=report['alerts'],
                mix={k:audio[k] for k in ('integrated_lufs','range_lu','truepeak_dbtp','samples',
                    'aac_offsets','events','paper','motion_audio','planting_rise_db','planting_above190_db','peak_ms','passband')},
                calls=[{k:row[k] for k in ('word','G','start_sample','end_sample','accent','over_db')}
                       for row in audio['word_clock']])


def chapter(review,s):
    start,stop = clk.HEAD[s-1]+1,clk.HEAD[s]
    old,last = PRIOR_CUTS[s-1]+1,PRIOR_CUTS[s]
    result = dict(chapter=s,prior_G=[old,last],current_G=[start,stop])
    for key,a,b,base in [('V7',old,last,review.parent/'V7'),('V8',start,stop,review)]:
        stats = tl.read(base/'observations.json')
        result[key] = {k:[v for v in stats[k] if a<=v['G']<=b] for k in ('pulses','review')}
    cues = [r['event'] for r in tl.read(OUT/'sound/placements.json') if start<=r['event']['frame']<=stop]
    result['sounds'] = [[f,[c['label'] for c in group]] for f,group in
                        groupby(sorted(cues,key=lambda r:r['frame']),lambda r:r['frame'])]
    flight = tl.read(review/'flight.json')
    if s in (5,6):
        result['smoke_patch_motion_from_previous_frame'] = flight['steam_motion']
        result['smoke_red_blue_mean_std_Ystd'] = [[r[k] for k in ('G','red_blue','deviation','luma_std')]
            for r in flight['steam_color'] if r['G']%2==0 or r['G']<=2265]
    if s==1:
        result['camera'] = flight['orbit']['outgoing']
    if s==2:
        result['cloud_motion_G610_to_682'] = flight['cloud_flow']
        result['cloud_highest_20_percent_luma'] = flight['cloud_tint']
    if s==3:
        result['top_y0_G_min900_1079_min967_975_max967_975'] = [
            [g,round(a,2),round(b,2),round(c,2)] for g,a,b,c in flight['moon_rim']['decoded']]
    if s==4:
        desk = OUT/'workshop'
        sheet = tl.read(desk/'cues.json')
        assert sheet['master_sha']==tl.read(OUT/'sound/mix.json')['master_sha']
        assert [r['G'] for r in sheet['rows']]==list(clk.CALLS[:3])
        result['launch'] = []
        for r in sheet['rows']:
            assert r['source']==tl.sha(desk/f"plates/{r['G']:04}.png")
            result['launch'].append(dict(G=r['G'],word=r['event']['word'],**r['launch'],
                deg_per_second=r['deg_per_second'],tip_m_per_s=r['tip_m_per_s'],gap_mm=r['gap_mm']))
        gaps = tl.read(desk/'contacts.json')
        result['contacts_mm'] = {}
        for key,a,b in [('chin',67,125),('rule',270,307),('pen',270,307)]:
            samples = [r['contacts'][key] for r in gaps['series'] if a<=r['time']<=b]
            values = [r['after'] for r in samples]
            result['contacts_mm'][key] = dict(G=[a+clk.HEAD[3],b+clk.HEAD[3]],count=len(samples),
                minimum=min(values),maximum=max(values),intersections=sum(r['hits_after'] for r in samples))
    if s==5:
        pad = tl.read(OUT/'pad/proof.json')
        result['prior_approach_G_horizon_y_camera_pan_tilt_px_per_frame'] = [
            [r['G'],round(r['horizon'],2),round(r['sky_px'],2) if r['F']>1 else None]
            for r in pad['prior_approach']]
        result['approach_G_horizon_y_camera_pan_tilt_px_per_frame_projected_height_px'] = [
            [r['G'],round(r['horizon'],2),round(r['sky_px'],2) if r['F']>1 else None,
             round(r['height_px'],2)] for r in pad['approach']]
        result['front_minus_back_rings_rods_Y'] = [
            [r['G'],round(r['rings'],2),round(r['rods'],2)] for r in pad['wire']]
        result['cover'] = pad['thresholds']
        result['right_x1075_1228_G_top40'] = pad['rising_right']
        result['incoming_light'] = flight['incoming_light']
        skin = flight['hull']
        result['hull_xywh'] = skin['xywh']
        result['hull_left_right_55px_opacity'] = [[r['G'],round(r['left'],4),round(r['right'],4)]
            for r in skin['V8']['series'] if 2246<=r['G']<=2256]
        result['hull_p_at_half_opacity'] = [skin[v]['half'] for v in ('V7','V8')]
        result['hull_last_p_at_50_25_10_percent_detail'] = [skin[v]['last'] for v in ('V7','V8')]
        result['front_xy'] = [{k:v for k,v in lane.items() if k in ('x','track')} for lane in pad['lanes']]
        result['heights'] = [[r['G'],round(r['z'],4),round(r['elevation'],3)] for r in pad['ascent']]
        result['opaque'] = [[r['G'],round(r['minimum'],6),r['warm_max']] for r in pad['pure']]
        result['central_igniter'] = pad['ignition']
        result['quench_audio'] = [[r['G'],round(r['mean'],4),round(r['gain'],5)]
            for r in tl.read(OUT/'sound/attenuation.json')['profile'] if r['G']>=2200]
    if s==6:
        result['camera'] = flight['lunar']
    if s==7:
        result['camera'] = flight['orbit']['incoming']
        result['visor'] = flight['reflected']
        result['panel'] = [[r['G'],round(r['panel'],4),round(r['response'],4)] for r in flight['orbit']['lamps']
                            if 2738<=r['G']<=2748 or 2789<=r['G']<=2802]
    return result


def make(take):
    folder,review = OUT/'prints'/take,OUT/'review'/take
    dest = review/'evidence'
    record = summary(folder,review)
    for s in range(8):
        data = record if s==0 else chapter(review,s)
        name = 'screening' if s==0 else f'cut{s}'
        content = ''.join(k+'  '+json.dumps(val,ensure_ascii=False,allow_nan=False)+'\n' for k,val in data.items())
        assert not re.search(r'(/Users/|/private/|/tmp/|/home/|https?://|file://|@|Bearer |Authorization:)',content)
        (dest/(name+'.txt')).write_text(content)
    print('通し復号',record['decoded'])
    print('検査票',len(list(dest.iterdir())))


if __name__=='__main__':
    name, = sys.argv[1:]
    assert name.isidentifier()
    make(name)
