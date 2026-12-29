"""同じ発射時点・同じカメラの新旧像を比較し、明るい差分を実際に落下する氷の投影と照合。"""
import argparse
from pathlib import Path
import sys
import cv2
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'pad'))
import audit
from audit import tl,clk,OUT,OLD,edit,volume,brine,Shards
import extract

LEFT=369
RIGHT=404
FOCUS=387
ROOT=OUT/'pad'/edit.FLIGHT


def project(swarm,p,c):
    xyz,v,rad,_=swarm.flight(p)
    camera=(xyz-c[:3])@c[3:12].reshape(3,3).T
    size=c[12]/np.maximum(.035,camera[:,2])
    xy=camera[:,:2]*size[:,None]+c[14:]
    r=rad[:,0]*size
    ok=(r>.5)&(camera[:,2]>.035)&(xy[:,0]>0)&(xy[:,0]<1280)&(xy[:,1]>0)&(xy[:,1]<720)
    return np.where(ok)[0],xy,r,v[:,2]


def clusters(old,new,width):
    # カメラと姿勢が一致する区間の上320px。画面下方の点火・飛沫・手前の煙を数えない。
    ratio=width/1280.
    def scale(m):
        a=m[:320]
        return a if width==1280 else cv2.resize(a,(width,round(320*ratio)),interpolation=cv2.INTER_AREA)

    lhs,rhs=map(scale,(old,new))
    mask=(np.min(rhs.astype('i2')-lhs.astype('i2'),axis=2)>=(28 if width==1280 else 17))
    mask&=rhs.mean(2)>=(134 if width==1280 else 102)
    _,labels,stats,centroids=cv2.connectedComponentsWithStats(mask.astype('u1'))
    good=np.where((stats[:,4]>=(2 if width==1280 else 1))&(stats[:,4]<200*ratio**2+5))[0]
    good=good[good!=0]
    return (centroids[good]+.5)/ratio,stats[good,4]


def measure(p,old,new,ice,previous):
    record=tl.read(ROOT/f'frames/{p:04}.json')
    base=tl.read(OLD/f'scene05/launch26WYZB/frames/{p:04}.json')
    cam=volume.coordinates(record,1280,720)
    assert np.max(np.abs(cam-volume.coordinates(base,1280,720)))<.00018
    distance,xy,r,speed=project(ice,p,cam)
    a,_,_,_=project(previous,p,cam)
    assert not len(a)
    assert len(distance)>0
    sample={}
    seen={}
    for width in (1280,240):
        centers,sizes=clusters(old,new,width)
        # 1つの差分が複数の破片に重なるときは距離が一番近いもの1つに割り当てる。
        dist=np.linalg.norm(centers[:,None,:]-xy[distance][None,:,:],axis=2)
        candidates=distance[dist.argmin(1)]
        matches=dist.min(1)<np.maximum(1.5,r[candidates]*.97)+(0.51 if width==1280 else 2.1)
        falling=matches&(speed[candidates]<0.)
        unique=np.unique(candidates[falling])
        sample[str(width)]=dict(clusters=len(centers),falling=int(falling.sum()),matched_ids=len(unique),
             small=int(np.sum((sizes<8)&falling)),wide=int(np.sum((sizes>=16)&falling)),
             area=int(sizes[falling].sum()))
        if width==1280:
            seen={int(i):xy[i].tolist() for i in unique}
    return sample,seen


def origin(take):
    import boards
    import media
    before=media.OLD_MOVIE
    home=OUT/'prints'/take
    after=home/media.FILM
    assert tl.sha(after)==tl.read(home/'encoded.json')['sha256'] and tl.sha(before)==media.OLD_SHA
    inputs=tl.read(home/'frames.json')
    frames=[clk.HEAD[4]+p-clk.OFFSET for p in range(LEFT,RIGHT+1)]
    for (g,buf),(ref,prior) in zip(extract.selected(after,frames),
            extract.selected(before,list(map(clk.v6,frames))),strict=True):
        assert clk.v6(g)==ref and inputs[g-1]['rgb']==media.watch.digest(buf)
        assert edit.ORIGIN[ref-1]['rgb']==media.watch.digest(prior)
        bgr=lambda b:np.frombuffer(b,dtype='u1').reshape(720,1280,3)
        yield g-clk.HEAD[4]+clk.OFFSET,bgr(prior),bgr(buf)


def render(picks):
    for p in picks:
        f=p-clk.OFFSET
        name=edit.file_code(f)
        g=clk.HEAD[4]+f
        yield p,tl.get(edit.old(clk.v6(g))),tl.get(ROOT/'prints'/name)


def check(items,full=False):
    ice=Shards()
    previous=brine.Ice()
    report=[]
    tracks={}
    for p,old,new in items:
        sample,found=measure(p,old,new,ice,previous)
        tracks[p]=found
        g=clk.HEAD[4]+p-clk.OFFSET
        report.append(dict(G=g,v6_G=clk.v6(g),sim=p,measure=sample))
    focus=next(r for r in report if r['sim']==FOCUS)
    assert focus['G']==2221 and focus['measure']['1280']['matched_ids']>=60
    assert focus['measure']['240']['matched_ids']>=4
    print('74秒',focus,flush=True)
    if not full:
        return report
    assert sorted(tracks)==list(range(LEFT,RIGHT+1))
    # 同じ破片が3コマ続けて明るく読め、画面上でも実際に下に動く組を照合。
    streaks=[]
    for p in range(LEFT+1,RIGHT):
        ids=set.intersection(*[set(tracks[p+t]) for t in (-1,0,1)])
        deltas=[tracks[p+1][i][1]-tracks[p-1][i][1] for i in ids]
        positive=[d for d in deltas if d>0.]
        streaks.append(dict(sim=p,matched=len(deltas),down=len(positive),
                            median=float(np.median(positive)) if positive else None))
    subset=[item for item in streaks if abs(item['sim']-FOCUS)<8]
    assert min(e['down'] for e in subset)>=4
    print('3コマ連続',next(r for r in streaks if r['sim']==FOCUS),flush=True)
    return dict(frames=report,focus=focus,tracks=streaks,source=tl.sha(__file__))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('take',nargs='?')
    cli=parser.parse_args()
    if cli.take:
        assert cli.take.isidentifier()
        tl.dump(OUT/'review'/cli.take/'frost.json',check(origin(cli.take),True))
    else:
        check(render((387,397)))
