"""同じ特徴点を3コマ追い、動きの引っかかりと面の明滅を調べる。映像を補間しない。"""
import argparse
from collections import deque
from pathlib import Path
import subprocess

import cv2
from PIL import Image, ImageDraw
import numpy as np

from boards import tl, clk, OUT, OLD_SHA, OLD_MOVIE, FILM, media


cv2.setNumThreads(1)
WIDTH,HEIGHT=640,360
LK=dict(winSize=(19,19),maxLevel=3,criteria=(3,20,.012))


def walk(center,other,pts):
    nxt,a,e=cv2.calcOpticalFlowPyrLK(center,other,pts,None,**LK)
    rev,b,f=cv2.calcOpticalFlowPyrLK(other,center,nxt,None,**LK)
    delta=np.linalg.norm(pts-rev,axis=1)
    inside=(nxt[:,0]>6)&(nxt[:,1]>6)&(nxt[:,0]<WIDTH-7)&(nxt[:,1]<HEIGHT-7)
    use=(a[:,0]==1)&(b[:,0]==1)&(e[:,0]<14)&(f[:,0]<14)&(delta<.45)&inside
    return nxt,use


def light(image,xy):
    # 強い動きボケを単一画素のちらつきとして数えないよう、半径約5pxの近傍を見る。
    low=cv2.GaussianBlur(image,(11,11),2.1)
    return cv2.remap(low,xy[:,None,:],None,cv2.INTER_LINEAR).astype('f')[:,0]


def movement(g,a,b,c):
    corners=cv2.goodFeaturesToTrack(b,440,.007,8,blockSize=5)
    row=dict(G=g,n=0,light=round(float(b.mean()-.5*(a.mean()+c.mean())),3))
    if corners is None:
        return row
    xy=np.ascontiguousarray(corners[:,0,:])
    prev,p=walk(b,a,xy)
    after,q=walk(b,c,xy)
    keep=p&q&(xy[:,0]>6)&(xy[:,1]>6)&(xy[:,0]<WIDTH-7)&(xy[:,1]<HEIGHT-7)
    row['n']=int(keep.sum())
    if row['n']<12:
        return row
    x,y,z=prev[keep],xy[keep],after[keep]
    # 距離は1280×720換算。中央のコマの同一点から前後を独立に観測した差。
    v0=(y-x)*2.
    v1=(z-y)*2.
    speed0=np.linalg.norm(v0,axis=1)
    speed1=np.linalg.norm(v1,axis=1)
    accel=np.linalg.norm(v1-v0,axis=1)
    residual=light(b,y)-.5*(light(a,x)+light(c,z))
    def pair(v):
        return np.round(np.percentile(v,[50,90]),3).tolist()
    row.update(speed=pair((speed0+speed1)*.5),accel=pair(accel),
               blink=pair(abs(residual)),bias=round(float(np.median(residual)),3))
    active=np.maximum(speed0,speed1)>1.2
    number=int(active.sum())
    row['moving']=number
    if number>=12:
        relative=(speed1-speed0)/(speed1+speed0+.001)
        reverse=((v0*v1).sum(axis=1)<-.5*speed0*speed1)&(np.minimum(speed0,speed1)>.8)
        def share(flag):
            return round(float(flag[active].mean()),4)
        row.update(brake=share(relative<-.75),surge=share(relative>.75),reverse=share(reverse))
    return row


def read_movie(path,expected,n,log):
    code=tl.sha(Path(__file__))
    assert tl.sha(path)==expected
    if log.exists():
        data=tl.read(log)
        if data['film']==expected and data['recipe']==code and len(data['frames'])==n-2:
            return data['frames']
    args=[*media.START,'-i',str(path),'-map','0:v:0','-vf',
          f'extractplanes=y,scale={WIDTH}:{HEIGHT}:flags=area','-fps_mode','passthrough',
          '-f','rawvideo','-pix_fmt','gray','pipe:1']
    frames=deque(maxlen=3)
    rows=[]
    size=WIDTH*HEIGHT
    with subprocess.Popen(args,stdout=subprocess.PIPE) as reader:
        try:
            for g in range(1,n+1):
                raw=reader.stdout.read(size)
                assert len(raw)==size
                frames.append(np.frombuffer(raw,'u1').reshape(HEIGHT,WIDTH))
                if len(frames)==3:
                    rows.append(movement(g-1,*frames))
                if g%400==0:
                    print(log.name,g,flush=True)
            assert not reader.stdout.read(1)
        finally:
            reader.stdout.close()
    assert reader.returncode==0 and len(rows)==n-2
    tl.dump(log,dict(film=expected,recipe=code,frames=rows))
    return rows


def candidates(rows):
    """閾値は確認箇所の抽出用。意図的なフラッシュ、振動や被写体交替も残す。"""
    hits=[]
    for i,r in enumerate(rows):
        if 5<=i<len(rows)-5:
            bias=[abs(k['light']) for k in rows[i-5:i]+rows[i+1:i+6]]
            if abs(r['light'])>max(1.5,4.*float(np.median(bias))):
                hits.append((r['G'],'light',r['light']))
        if r['n']<24:
            continue
        for action in ('brake','surge','reverse'):
            if r.get('moving',0)>=24 and r.get(action,0)>.55:
                hits.append((r['G'],action,r[action]))
        if i<5 or i+5>=len(rows):
            continue
        near=[k['blink'][1] for k in rows[i-5:i]+rows[i+1:i+6] if k['n']>=24]
        if len(near)>=6 and r['blink'][1]>max(6.,float(np.median(near))*3.5):
            hits.append((r['G'],'blink',r['blink'][1]))
    return hits


def control():
    rows=read_movie(OLD_MOVIE,OLD_SHA,3456,OUT/'reference/motion-v6.json')
    hits=candidates(rows)
    print('V6',len(hits),hits[:24])
    return rows


STEPS=(757,797,830,858,882,901)
SAMPLES=[
    ('草の揺れと6回の振動',738,905,STEPS),
    ('足元から見上げる',898,929,(901,916)),
    ('左手を下ろす',1496,1575,(1516,1532,1551)),
    ('発射場に近づく',1868,1933,(1933,)),
    ('点火から離床',2054,2249,(2122,2179)),
    ('接地から影と全景へ',2354,2458,(2374,2416)),
    ('旗から通信へ',2459,2640,(2490,2560)),
    ('バイザーと操縦席',2639,2845,(2641,2728)),
]


def observations(rows):
    alerts=candidates(rows)
    impacts=[]
    other=[]
    for g,kind,value in alerts:
        frame=dict(G=g,measure=kind,value=value)
        if kind in ('brake','surge','reverse') and any(s<=g<=s+6 for s in STEPS):
            impacts.append(frame)
        else:
            other.append(frame)
    return dict(total=len(rows),reliable=sum(1 for r in rows if r['n']>=12),
                pulses=impacts,review=other)


def portion(rows,start,end):
    sel=[r for r in rows if start<=r['G']<=end and r['n']>=12]
    def stats(key):
        return dict(peak=max((r[key][1],r['G']) for r in sel),
                    p95=round(float(np.percentile([r[key][1] for r in sel],95)),3))
    return dict(span=[start,end],usable=len(sel),speed=stats('speed'),luma=stats('blink'))


def page(old,new,target):
    font=media.watch.panels.font
    base=Image.new('RGB',(1500,1400),'#0d1117')
    art=ImageDraw.Draw(base)
    light='#ebeff6'
    secondary='#a2b0c3'
    colors=('#a3b2c9','#f29d71')
    def line(x,y,txt,size=17,fill=light,anchor='la'):
        art.text((x,y),txt,font=font(size),fill=fill,anchor=anchor)
    line(42,30,'Dear Mars     /     V7     動きと明るさの照合',26)
    line(1148,37,'V6   監督修正版',18,colors[0])
    line(1336,37,'V7   上映用',18,colors[1])
    line(42,84,'同じ特徴点の前後を追跡しました。下の目盛りは V7 の通しコマ番号です。発射と月面は演技の時刻を合わせています。',18,secondary)
    line(312,145,'移動量    px / コマ',19)
    line(898,145,'明るさの揺れ    Y 値の差',19)
    for i,(title,a,b,events) in enumerate(SAMPLES):
        y=196+i*136
        line(42,y+16,title,19)
        line(42,y+54,f'G{a} – {b}',16,secondary)
        for x,key in ((310,'speed'),(896,'blink')):
            ref=clk.v6(a)
            assert clk.v6(b)-ref==b-a
            series=[rows[p-2:p-1+b-a]for rows,p in ((old,ref),(new,a))]
            gmax=max(r[key][1] for group in series for r in group if key in r)
            ceiling=max(.5,np.ceil(gmax*2)/2)
            width,height=533,84
            def px(k):
                return x+round(width*k/(b-a))
            for fraction in (0.,.5,1.):
                v=y+round(height*fraction)
                art.line((x,v,x+width,v),'#303945')
            line(x-9,y,f'{ceiling:g}',15,secondary,'rm')
            line(x-9,y+height,'0',15,secondary,'rm')
            for g in events:
                pos=px(g-a)
                art.line((pos,y,pos,y+height),'#536071')
                line(pos,y+height+7,str(g),14,secondary,'ma')
            for group,color in zip(series,colors):
                assert len(group)==b-a+1
                last=None
                for k,r in enumerate(group):
                    if key not in r:
                        last=None
                        continue
                    point=(px(k),y+round(height*(1.-r[key][1]/ceiling)))
                    if last:
                        art.line([last,point],fill=color,width=2)
                    last=point
    line(42,1314,'各コマ上で追跡できた点の90パーセンタイル。12点未満の区間は空欄。移動量は1280 × 720換算で、撮影機の速度と被写体の動きの両方を含みます。',16,secondary)
    line(42,1350,'明るさの揺れは前後の平均と中央コマの局所輝度との差です。点火や反射でも大きくなるため、山の部分は映像に戻って確認します。',16,secondary)
    base.save(target)


def report(take,old):
    home=OUT/'prints'/take
    review=OUT/'review'/take
    review.mkdir(parents=True,exist_ok=True)
    sha=tl.read(home/'encoded.json')['sha256']
    rows=read_movie(home/FILM,sha,clk.N,review/'motion-v7.json')
    plot=review/'cadence.png'
    page(old,rows,plot)
    shots=[dict(name=s,v6=portion(old,clk.v6(a),clk.v6(b)),v7=portion(rows,a,b))
           for s,a,b,_ in SAMPLES]
    data=dict(film=sha,previous=OLD_SHA,chart=tl.sha(plot),baseline=observations(old),
              result=observations(rows),periods=shots)
    tl.dump(review/'cadence.json',data)
    print('V7',data['result']['review'])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('take',nargs='?')
    target=p.parse_args().take
    old=control()
    if target is not None:
        assert target.isidentifier()
        report(target,old)
