"""AVPlayerで等速試写した全コマの表示時計と、再生時の左右の音を独立に照合。"""
import argparse
from pathlib import Path

import numpy as np

from schedule import once
from clock9 import FPS, SPF, RATE, sha, check, load
from foley import raw


def correlate(stereo,heard,first):
    """無音を相関1と見なさない。左右別、原時計の同じ標本番号で、末尾の端数まで比べる。"""
    check(stereo.shape==heard.shape and stereo.ndim==2 and stereo.shape[1]==2
          and len(stereo)>0 and len(stereo)%SPF==0,'ステレオの標本数')
    rows=[]
    for i in range(0,len(stereo),RATE):
        a=stereo[i:i+RATE].astype('float64')
        b=heard[i:i+RATE].astype('float64')
        aa=np.linalg.norm(a,axis=0)
        bb=np.linalg.norm(b,axis=0)
        err=np.linalg.norm(a-b,axis=0)/len(a)**.5
        score=[]
        for c in range(2):
            if aa[c]<.0002 or bb[c]<.0002:
                score.append(None)
                check(err[c]<.00001,f"無音区間 G{first+i//SPF} ch{c}")
                continue
            dot=float(a[:,c]@b[:,c]/aa[c]/bb[c])
            check(dot>.997 and .98<bb[c]/aa[c]<1.02,f"再生音の同期・左右・レベル G{first+i//SPF} ch{c}")
            score.append(round(dot,9))
        rows.append(dict(G=first+i//SPF,frames=len(a)//SPF,correlation=score,
                         peak=np.abs(b).max(axis=0).round(7).tolist(),rms_error=err.round(9).tolist()))
    return rows


def clock(data,first,count):
    check(count>=4 and first>=1,'上映Gと枚数')
    check(data['window'] and data['rate']==1 and data['first']==first,'等速表示')
    check(data['errors']==[] and not data['missing'] and not data['dropped'],'表示漏れ・再生エラー')
    check(data['total']==data['unique']==len(data['marks'])==count,'表示回数')
    check(abs(data['duration']-count/FPS)<1./FPS and abs(data['elapsed']-count/FPS)<.1,'上映時間')
    check(data['channels']==2 and data['sampleRate']==RATE and data['samples']==count*SPF,'再生時の音声')
    stamps=np.asarray(data['marks'],dtype='float64')
    check(stamps.shape==(count,4) and np.isfinite(stamps).all(),'表示時計の形式')
    g,host,pts,item=stamps.T
    check(np.array_equal(g,np.arange(first,first+count)),'上映順')
    check(np.allclose(pts,np.arange(count)/FPS,atol=1.e-5,rtol=0.),'表示PTS')
    check(np.max(np.abs(item-pts))<1./FPS,'取得時刻と表示PTSのずれ')
    check(np.all(np.diff(host)>0.) and np.all(np.diff(item)>0.),'表示時計の前後退')
    # 先頭コマは音声出力の準備中にも表示される。時計が進んだ直後から壁時計と突き合わせる。
    start=host[1]-item[1]
    drift=(host[1:]-start)-item[1:]
    check(np.max(np.abs(drift))<1./FPS,'再生速度の逸脱')
    return dict(warmup_ms=round(float(start)*1000,3),drift_ms=round(float(np.max(np.abs(drift)))*1000,3),
                present_ms=np.round(np.percentile(1000.*np.diff(host[1:]),[1,50,99]),3).tolist(),
                latest_ms=round(float((item-pts).max()*1000),3))


def inspect(movie,log,first,count):
    record=log/'playback.json'
    pcm=log/'tap.f32'
    data=load(record)
    timing=clock(data,first,count)
    stereo=raw(movie)
    n=count*SPF
    check(n<=len(stereo)<n+1024 and np.isfinite(stereo).all(),'音源の復号')
    heard=np.fromfile(pcm,'<f4').reshape(-1,2)
    check(len(heard)==n and np.isfinite(heard).all() and np.abs(heard).max()<1.,'試写中の音')
    rows=correlate(stereo[:n],heard,first)
    bounds=[min((r['correlation'][k] for r in rows if r['correlation'][k] is not None),default=None)
            for k in (0,1)]
    summary=dict(first=first,last=first+count-1,frames=count,rate=data['rate'],elapsed=data['elapsed'],
                 audio_samples=n,peak=data['peak'],minimum=bounds,timing=timing)
    return dict(summary=summary,film=sha(movie),tap=sha(pcm),record=sha(record),
                program=sha(Path(__file__)),player=sha(Path(__file__).with_name('theatre.swift')),
                player_record=data,stereo=rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('movie',type=Path)
    p.add_argument('playback',type=Path)
    p.add_argument('first',type=int)
    p.add_argument('count',type=int)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    check(a.first>0 and a.count>3 and a.output.suffix=='.json','上映範囲と記録先')
    result=inspect(a.movie,a.playback,a.first,a.count)
    once(a.output,result)
    print(result['summary'])
