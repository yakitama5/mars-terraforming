"""原板、見本、窓への接続を同じ時計で比較。実画の円周と月面を再測定。"""
import hashlib
import math
from pathlib import Path
import subprocess

import cv2
import numpy as np

import anchor as a
from timeline import sha, read, dump

OUT=a.ROOT
KEYS=[1178,1186,1194,1208,1229,1245,1261,1279,1294,1306,1328,1344,1355,1362,1384,1385,1415,1448,1471,1510]
CUTS=[1085,1135,1165,1180,1208,1261,1306,1359,1383,1384,1385,1386,1400,1425,1440,1465,1490,1515,1540,1570]
CROPS=[1208,1245,1261,1279,1306,1344,1359,1384,1385,1448,1471,1510]


def circle(gray,x,y,r):
    # 約1°間隔の半直線で最大勾配付近を探す。雲の通過で輪郭が読めないところは除外。
    theta=np.arange(360,dtype='f')[:,None]*np.pi/180
    off=np.linspace(-7.,7.,57,dtype='f')
    u=(x-.5+np.cos(theta)*(r+off)).astype('f')
    v=(y-.5+np.sin(theta)*(r+off)).astype('f')
    line=cv2.remap(gray,u,v,cv2.INTER_LINEAR).astype('f')
    g=np.maximum(0,line[:,:-6]-line[:,6:])
    strong=g.max(1)>50
    g[g<g.max(1)[:,None]*.24]=0
    d=(g@off[3:-3])/(1.e-6+g.sum(1))
    mask=strong.copy()
    A=np.hstack([np.cos(theta),np.sin(theta),np.ones_like(theta)])
    for _ in range(3):
        if mask.sum()<80:return None
        params=np.linalg.lstsq(A[mask],d[mask],rcond=None)[0]
        mask=strong&(abs(A@params-d)<.9)
    return dict(x=float(x+params[0]),y=float(y+params[1]),r=float(r+params[2]),rays=int(mask.sum()))


def normalized(gray,x,y,r):
    axis=np.arange(-103.5,104.,dtype='f')/96*r
    return cv2.remap(gray,*[t.astype('f') for t in np.meshgrid(x-.5+axis,y-.5+axis)],cv2.INTER_LINEAR)


def landmark(texture,ref):
    # 右上暗部の直径より広い窓で拡大率を揃え、対応点のずれを二次近似。
    region=texture[47:125,92:170]
    result=cv2.matchTemplate(region,ref[53:119,98:164],cv2.TM_CCOEFF_NORMED)
    _,peak,_,(u,v)=cv2.minMaxLoc(result)
    def refine(vals,k):
        if k==0 or k+1==len(vals):return float(k)
        l,m,r=vals[k-1:k+2]
        return float(k+.5*(l-r)/(l-2*m+r+1.e-9))
    return [refine(result[v],u)-6,refine(result[:,u],v)-6,peak]


def star(gray,rot,focal):
    # G1359 左上原点で (787,185) に見える星を全コマで追う。
    origin,rf,*_=a.source(3,275)
    vec=rot.T @ origin[:3,:3] @ np.array([(787.5-640)/rf,(360-185.5)/rf,-1.])
    x,y=640-focal*vec[0]/vec[2],360+focal*vec[1]/vec[2]
    if not (6<x<1274 and 6<y<714):return None
    i,j=int(x),int(y)
    patch=gray[j-4:j+5,i-4:i+5].astype('f')
    light=np.maximum(0.,patch-np.median(patch)-2.)
    if light.max()<6:return None
    yy,xx=np.indices(light.shape)
    return [float((light*xx).sum()/light.sum()+i-3.5-x),float((light*yy).sum()/light.sum()+j-3.5-y)]


def row(g,before,after,ref):
    s,f=(3,g-1084) if g<=1384 else (4,g-1384)
    cam, lens, el, tilt, x,y,r=a.source(s,f)
    old=[x,y,r]
    original_lens=lens
    rot=cam[:3,:3]
    if 1181<=g<=1361:
        rot,lens,tilt,x,y,r,_=a.camera(f)
    result=dict(G=g,scene=s,f=f,original=old,projected=[x,y,r],original_deg=math.degrees(el),
                pitch=math.degrees(tilt),focal_px=lens,rotation=rot.tolist(),sha=hashlib.sha256(after).hexdigest())
    if 1148<=g<=1590:
        gray=cv2.cvtColor(after,cv2.COLOR_BGR2GRAY)
        fit=circle(gray,x,y,r)
        result['observed']=fit
        if 1181<=g<1206:
            # 接写へ寄る間は露光を分ける。旧・新のどちらの世界にも単独で属さない。
            result['transition']='incoming'
            result['disk_mix']=a.ease(96,111,f)*a.ease(106,122,f)
        if 1345<=g<=1361:
            result['transition']='outgoing'
            result['disk_mix']=1.-a.ease(260,278,f)
        if 1208<=g<=1384:
            bgr=cv2.imread(str(a.OUT/'B/01/decoded'/f'{g}.png'))
            h,w=bgr.shape[:2]
            for key,img,scale in [('C',before,1.),('B',bgr,w/1280)]:
                original_fit=circle(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY),
                                    old[0]*scale,old[1]*scale,old[2]*scale)
                if original_fit:
                    ox,oy=original_fit['x'],original_fit['y']
                    optical=original_lens*scale
                    axis=cam[:3,:3] @ np.array([(ox-img.shape[1]/2)/optical,
                                                (img.shape[0]/2-oy)/optical,-1.])
                    result[key+'_measured_deg']=math.degrees(math.asin(axis[2]/np.linalg.norm(axis)))
        if fit is not None:
            ray=rot @ np.array([(fit['x']-640)/lens,(360-fit['y'])/lens,-1.])
            result['measured_deg']=math.degrees(math.asin(ray[2]/np.linalg.norm(ray)))
        result['feature']=landmark(normalized(gray,x,y,r),ref)
        result['star']=star(gray,rot,lens)
    if 1280<=g<=1384:
        horizon=int(math.ceil(360+lens*math.tan(tilt)))
        result['horizon']=horizon
        sea=after[horizon:]
        if sea.size:
            result['sea_error']=int(cv2.absdiff(sea,before[horizon:]).max())
            hot=np.maximum(0.,sea[:70,:,1].astype('f')-135)
            if hot.sum()>100:
                result['reflection_x']=float(np.average(np.arange(1280)+.5,weights=hot.sum(0)))
    return result


def write(name,tiles,n):
    assert len(tiles)%n==0
    assert cv2.imwrite(str(OUT/name),np.vstack([np.hstack(tiles[i:i+n]) for i in range(0,len(tiles),n)]))


def label(img,g):
    cv2.putText(img,f'G{g}',(6,17),cv2.FONT_HERSHEY_SIMPLEX,.44,(65,219,248),1,cv2.LINE_AA)
    return img


def main():
    cv2.setNumThreads(1)
    manifest=read(OUT/'exposures.json')
    assert manifest['code']==sha(a.__file__)
    index={p['G']:p for p in manifest['frames']}
    ref=normalized(cv2.imread(str(a.STILL),cv2.IMREAD_GRAYSCALE),*a.source(3,124)[4:])
    movie=OUT/'compare.mp4'
    cmd=['ffmpeg','-y','-nostdin','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s','1280x360',
         '-r','30','-i','-','-filter_threads','1','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
         '-an','-c:v','libx264','-threads','1','-crf','10','-colorspace','bt709','-color_trc','iec61966-2-1',
         '-color_primaries','bt709',str(movie)]
    log=[]
    small=[]
    links=[]
    crops=[]
    texture=[]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as stream:
        for g in range(1085,1625):
            before=a.plate(g)
            assert before.shape==(720,1280,3)
            if g in index:
                p=OUT/'plates'/f'{g}.png'
                assert sha(p)==index[g]['output']
                after=cv2.imread(str(p))
            else:
                after=before
            item=row(g,before,after,ref)
            if log:
                item['delta']=float(cv2.absdiff(after,last).mean())
            log.append(item)
            last=after
            pair=np.hstack([before,after])
            stream.stdin.write(cv2.resize(pair,(1280,360),interpolation=cv2.INTER_AREA).tobytes())
            if g in KEYS:
                small.append(label(cv2.resize(pair,(480,135),interpolation=cv2.INTER_AREA),g))
            if g in CUTS:
                links.append(label(cv2.resize(after,(320,180),interpolation=cv2.INTER_AREA),g))
            if g in CROPS:
                parts=[]
                for img,pos in [(before,item['original']),(after,item['projected'])]:
                    x,y,r=pos
                    l=max(0,round(x)-256)
                    t=max(0,round(y)-256)
                    parts.append(img[t:t+512,l:l+512])
                crops.append(label(np.hstack(parts),g))
                texture.append(label(normalized(after,*item['projected']),g))
        stream.stdin.close()
        assert stream.wait()==0
    write('compare.png',small,2)
    write('links.png',links,4)
    write('surface.png',texture,4)
    for i in range(0,len(crops),3):write(f'native-{1+i//3}.png',crops[i:i+3],1)
    dump(OUT/'track.json',dict(script=sha(Path(__file__)),movie=sha(movie),frames=log))
    assert len(set(p['sha'] for p in log))==540
    assert max(p.get('sea_error',0) for p in log)==0
    print('OK',len(log),flush=True)


if __name__=='__main__':
    main()
