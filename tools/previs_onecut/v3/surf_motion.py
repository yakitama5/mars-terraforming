"""プレビューと本番の月・雲・海を、映像で追える動きと物理時計の両方で検査する。"""
from pathlib import Path
import json
import subprocess
import sys
import numpy as np

from encode import OUT,digest,command
from edge_motion import match
from swell import seconds


def clock(rows,fps,offset):
    visible=[]
    for frame,row in rows:
        samples=row.get('sea')
        if samples is None:
            continue
        if (abs(samples['time_s']-seconds(frame+offset))>1.e-6 or
            samples['minimum']<=0 or not 0<samples['whitecaps']<1):
            raise ValueError(('波面反転、時計または泡の分布',frame))
        if visible and abs(samples['time_s']-visible[-1]['time_s']-1/fps)>1.e-6:
            raise ValueError(('海の時刻が飛んだ',frame))
        visible.append(dict(frame=frame,**samples))
    if not visible:
        raise ValueError('海面のデータなし')
    return dict(frames=len(visible),first=visible[0],last=visible[-1],
                min_jacobian=min(r['minimum'] for r in visible),
                whitecap_range=[x(r['whitecaps'] for r in visible) for x in (min,max)])


def clouds_and_surf(image,previous,bounds):
    width=640
    height=360
    # 曲率の大きい月面を除いて薄雲を追う。海は光の道と外側を別に計る。
    u,v,d=bounds
    result={}
    for name,xs,ys in (('cloud',range(55,614,65),range(42,321,52)),
                       ('crest',range(38,610,32),range(275,338,20))):
        sample=[]
        for x in xs:
            for y in ys:
                if name=='cloud' and np.hypot(x-u*width,y-v*height)<d*height*.60+14:
                    continue
                first=match(image,previous,x,y,r=7,window=11)
                if first is None:
                    continue
                second=match(previous,image,x+round(first[0]),y+round(first[1]),r=7,window=11)
                if second is not None and np.linalg.norm(np.add(first[:2],second[:2]))<1.2:
                    sample.append([x,y,*first])
        if sample:
            a=np.array(sample)
            result[name]=dict(n=len(a),median_xy=np.median(a[:,2:4],axis=0).tolist(),
                 speed=float(np.median(np.linalg.norm(a[:,2:4],axis=1))),
                 matches=sample)
    return result


def scan(name):
    root=OUT/name
    meta=json.loads((root/'motion_metrics.json').read_text())
    path=OUT/meta['mp4']
    if digest(path)!=meta['sha256']:
        raise ValueError('試写または本編が変化')
    fps=meta['fps']
    items=[]
    for row in meta['luma']:
        n=row['source']
        item=json.loads((root/f'{n:04}.json').read_text())
        items.append((n,item['hidden']))
    result=dict(mp4_hash=meta['sha256'],units='画面640×360のpx/復号コマ、輝度0〜255',
                physics=clock(items,fps,0))
    log=[]
    proc=subprocess.Popen(command('-i',path,'-vf','scale=640:360:flags=area',
                       '-pix_fmt','gray','-fps_mode','passthrough','-f','rawvideo','-'),stdout=subprocess.PIPE)
    with proc:
        previous=None
        for n,row in items:
            y=np.frombuffer(proc.stdout.read(640*360),dtype=np.uint8).reshape(360,640).astype('f')
            if (182<=n<=238 or 348<=n<=420) and previous is not None:
                record=clouds_and_surf(y,previous,row['orb'])
                key='cloud' if n<300 else 'crest'
                area=slice(45,320) if key=='cloud' else slice(265,359)
                delta=abs(y[area]-previous[area])
                if not np.any(delta):
                    raise ValueError(('画の停止',n))
                section=record.get(key,{})
                log.append(dict(frame=n,section=key,change=float(delta.mean()),side_change=float(delta[:,:191].mean()),
                                reflection_change=float(delta[:,274:366].mean()),**section))
            previous=y
        if proc.stdout.read(1) or proc.wait():
            raise ValueError('復号時刻の不一致')
    for key in ('cloud','crest'):
        subset=[r for r in log if r['section']==key]
        out=[r for r in subset if 'speed' in r]
        summary=dict(frames=len(subset),tracked_frames=len(out),pairs=sum(r['n'] for r in out))
        for field in ['speed','change','side_change','reflection_change']:
            a=[r[field] for r in subset if field in r]
            summary[field]=np.percentile(a,[0,50,100]).round(4).tolist() if a else []
        result[key]=summary
    print(result)
    result['rows']=log
    (root/'surface_time.json').write_text(json.dumps(result,ensure_ascii=False,allow_nan=False))


if __name__=='__main__':
    scan(sys.argv[1])
