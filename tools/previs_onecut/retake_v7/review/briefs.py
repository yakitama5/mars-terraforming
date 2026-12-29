"""独立審査用。全員が同じ長い撮影票を読む代わりに、必要な測定値を映像ごとに渡す。"""
from pathlib import Path
import json

# どの合否判定にも元データを使用する。短縮版の桁は人が読むためのもの。
def short(value):
    if isinstance(value,dict):
        return {k:short(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):
        return [short(v) for v in value]
    if isinstance(value,float):
        return round(value,5)
    return value


def subset(record,names):
    return {k:record[k] for k in names.split()}


def save(directory,source):
    context=subset(source,'movie seconds count video_rate unique_yuv zero_drift')
    flight,moon,sound=(source[k] for k in ('flight','moon','sound'))
    drift=source['motion']['review']
    def focus(a,b):
        return [k for k in drift if a<=k['G']<=b]
    smoke={k:v for k,v in source['vapour'].items() if k not in ('curve','audio')}
    landing=subset(moon,'field_mm shadow_gap_mm tip_G contact gap_mm impact_samples max_speed_mps shadow_enter_G')
    landing['slide']=subset(moon['slide'],'travel_mm projected_px peak_px_per_frame end_frame')
    if 'ejecta' in moon:
        landing['ejecta']=moon['ejecta']
    messages={
        'Chin':dict(hand=source['hand'],motion=focus(1385,1599)),
        'Fire':dict(sound=sound,motion=focus(1934,2182),
                    engine=subset(flight,'reflected pressure_first_G pressure_full_G rise_first_G'),
                    ignition=source['events']['ignition']),
        'Flight':dict(engine=flight,vapour=smoke,motion=focus(2160,2310)),
        'Soil':dict(impact=landing,smoke=smoke,sound=subset(sound,'planting_peak_ms planting_above190_db'),
                    motion=focus(2281,2455)),
        'Orbit':dict(moon=subset(moon,'shots gold_overlap gold handoff'),emblem=source['emblem'],
                     motion=focus(2440,2780)),
        'Look':dict(color=source['color'],motion=focus(1,1933)+focus(2781,3200)),
        'Joins':dict(subset(source,'psnr_min motion chapters alerts unique_luma realtime_s events'),
                     sound=subset(sound,'aac_offsets rate pcm_samples truepeak_dbtp integrated_lufs')),
    }
    for key,entry in messages.items():
        path=Path(directory)/('brief-'+key+'.json')
        payload=short(dict(context,**entry))
        path.write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
