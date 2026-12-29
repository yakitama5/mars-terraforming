"""海の見え方と波の連続性、雲の風とカメラ由来の変位を分けて作図。"""
from source03 import *
import sys
sys.path[:0]=[str(PRIOR),str(LOCAL.parent),str(BASE/'v3')]
from lab import plot
from PIL import Image
import numpy as np
sys.path.insert(0,str(BASE/'v3'))
import tide_match
OLD=BASE/'assets/v2_gallery_models/_pipeline_runs/v3/scene03_720p30_mb_v3'

def bands(take):
    records=read(CACHE/'survey01/trace.json')['rows']
    moon={q['frame']:q['moon_px'][0]/1280 for q in records}
    def result(folder,t):
        images=[np.asarray(Image.open(folder/f'{n:04}.png'),dtype='f')@np.array([.2126,.7152,.0722],'f')for n in t]
        y=tide_match.measure(np.stack(images))
        return {k:np.asarray(v).tolist()for k,v in y.items()}
    t=np.arange(286,301)
    actual=result(take/'frames',t)
    previous=result(OLD,t+120)
    offset=np.subtract(actual['peak_x'],[moon[f]for f in t])
    plot(take/'qa/reflection.png','反射の道と両側の海　終端15コマ　同位相のv3と新原画',t,[
        (unit,{'v4':actual[k],'v3':previous[k]})for k,unit in [('path_Y','path Y'),('flanks_Y','flank Y'),
             ('path_highlight','bright'),('clip','Y >= 250'),('peak_x','x / w')]])
    stats={k:dict(mean=float(np.mean(v)),max_step=float(abs(np.diff(v)).max()))for k,v in actual.items()}
    dump(take/'qa/reflection.json',dict(v3=previous,stills=actual,offset_x=offset.tolist(),stats=stats))
    print('TIDE',stats,offset.mean(),np.abs(offset).max())
    assert abs(offset.mean())<.04
    return stats

def wind():
    cloud=read(BANK/'clouds.json')
    t=np.asarray([r['frame']for r in cloud['rows']])
    col=lambda name:np.array([[c[name]for c in r['clouds']]for r in cloud['rows']])
    speed=col('speed_m_s')
    wind=col('wind_px_s')
    camera=col('camera_px_s')
    relative=col('relative_moon_px_s')
    groups=lambda m:{f'{int(row[1])} m':v for row,v in zip(cloud['input'],m.T)}
    series=[('m/s',groups(speed)),('px/s',groups(wind[:,:,0])),('px/s',groups(camera[:,:,0])),('px/s',groups(relative[:,:,0]))]
    plot(BANK/'parallax.png','雲　風速・風の投影・カメラによる横移動・月との相対移動（横）',t,series,[55,124,194,240,300])
    summary={}
    for i,spec in enumerate(cloud['input']):
        peak=wind[t==124,i,:][0]
        summary[str(spec[1])]=dict(wind_ref=spec[-2],wind_mean=float(speed[:,i].mean()),
           projected_f124=peak.tolist(),centroid_error_m=float(col('position_error_m')[:,i].max()),
           bbox_min_z=float(col('low_bbox_z')[:,i].min()))
    dump(BANK/'wind_check.json',summary)
    print('WIND',summary)
if __name__=='__main__':
    if sys.argv[1]=='weather':wind()
    else:bands(CACHE/sys.argv[1])
