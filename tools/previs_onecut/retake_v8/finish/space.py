"""再撮影した宇宙船、バイザーと火星。タイトル、翼の積分露光、最終暗転を保つ。"""
from pathlib import Path
import sys
import cv2
import numpy as np

from pad import BASE, OUT, HEAD, SHIFT, tl, stock, response, ramp, blur
from timeline import film

RUSHES = OUT/'orbit'
HULL = RUSHES/'Quartz01'
CABIN = RUSHES/'scene07/Signal01'
EVA = OUT/'lunar/scene06/Regolith01'


def take(s,f):
    if s==1 and 61<=f<=213:
        return HULL/'outbound'
    if s==6 and 6<=f<=343:
        return EVA
    if s==7:
        if 73<=f<=184:
            return CABIN
        if 185<=f<=270:
            return HULL/'orbital'
        if 271<=f<=419:
            return HULL/'aurora30D'


def raw(s,f):
    home = take(s,f)
    src = home/f'frames/{f:04}.png'
    row = tl.read(src.with_suffix('.json'))
    assert row['frame']==f and row['sha256']==tl.sha(src)
    base = tl.get(src)
    info = dict(take=str(home.relative_to(OUT)),input=src,sha=row['sha256'],
                record=tl.sha(src.with_suffix('.json')),samples=row['samples'])
    if s==1:
        assert row['motion_blur'] and row['samples']==32 and row['G']==f
    elif s==7:
        t = f+360
        assert row['state']['setting']['device']=='GPU' and row['mode']=='main'
        assert row['exposure']==[f-.25,f+.25]
        if f>313:
            info['sphere'] = stock.skyplate.match_mars(f,row['state']['view'])
        if home==CABIN:
            info['signal'] = row['state']['signal']
            assert info['signal']['G']==HEAD[6]+f
        if film.opacity(t)>0.:
            base = film.develop(base,t)
    else:
        assert s==6 and row['variant']=='main'
        # 砂粒同士の微細な陰影は光学系で描く。乳剤は引きの動きに合わせて戻す。
        q = .167+.273*film.smooth(f,104,182)+.56*film.smooth(f,292,343)
        base = cv2.addWeighted(base,1.-q,film.develop(base,f),q,0.)
        info['archive'] = q
    return stock.finish(base,s,f),info


def blend(s,f):
    # レールが元の軌道に戻った区間だけ塗装の反射を移す。移動中の二重像を作らない。
    if s==1:
        return float(ramp(f,60.,64.)*ramp(f,214.,197.))
    if s==7:
        return float(ramp(f,72.,80.)*ramp(f,420.,390.))
    return float(ramp(f,344.,336.))


def develop(s,f,original):
    image,info = raw(s,f)
    g = HEAD[s-1]+f
    b = response.transform(image,g+(SHIFT if s>=6 else 0))
    q = blend(s,f)
    if q<1.:
        b = cv2.addWeighted(original,1.-q,b,q,0.)
    info['take_fraction'] = q
    return b,info


def globe(bgr,s,f):
    """視線と実球から外縁での光路と、地表の面が正対する割合を求める。"""
    g = HEAD[s-1]+f
    if s in (1,2):
        amount = float(ramp(g,154.,198.)*ramp(g,506.,465.))
    elif s==7:
        amount = float(ramp(f,340.,382.)*ramp(f,559.,523.))
    else:
        amount = 0.
    if not amount:
        return bgr,None
    h,w = bgr.shape[:2]
    report = {}
    d,radius = stock.skyplate.surface(s,f,h,w,report)
    if d.max()<=0.:
        return bgr,None
    rs = np.sin(np.deg2rad(report['angle']))
    c = np.sqrt(1.-rs*rs)
    bearing = c+d*(rs*rs/(radius*c))
    mu = np.sqrt(np.maximum(0.,1.-(1.-bearing**2)/(rs*rs))).astype('f')
    rgb = bgr.astype('f')
    blue,green,red = cv2.split(rgb)
    y = .2126*red+.7152*green+.0722*blue
    # 色の薄い題字と流星の芯は避ける。赤土と影の起伏だけを拾う。
    skin = ramp(red-blue,12.,53.)*ramp(y,11.,45.)*ramp(y,227.,179.)
    skin *= ramp((red-blue)/(red+1.),.14,.433)
    mask = (amount*skin*ramp(d/radius,.0,.024)).astype('f')
    if mask.max()<1.e-4:
        return bgr,None
    near = ramp(mu,.386,.93)
    far = ramp(mu,.804,.083)
    lit = ramp(y,38.,156.)
    fine = blur(y,1.31)
    mid = blur(y,4.97)
    # 地形の数画素の陰影を通し、縁でのみ空気光が手前の赤を弱める。
    broad = cv2.resize(cv2.GaussianBlur(cv2.resize(y,(w//5,h//5),
                       interpolation=cv2.INTER_AREA),(0,0),4.7),(w,h),interpolation=cv2.INTER_CUBIC)
    detail = np.clip(.421*(fine-mid)+.247*(mid-broad),-13.,13.)
    value = (near*.777+.368)*detail+(.072*near-.088*far-.016)*y
    value += (lit-.544)*8.4
    # 夕側は薄い青、光の当たる台地は黄土色。色相の山を正面に固定しない。
    dust = 6.55*far-4.39*near*lit+2.87*(1.-lit)
    full = rgb+mask[:,:,None]*(value[:,:,None]+dust[:,:,None]*np.array([1.,.093,-.634],'f'))
    frame = np.rint(full).clip(0,255).astype('u1')
    report.update(opacity=amount,terrain=float(mask.mean()),mu_max=float(mu.max()),
                  mean=float(cv2.absdiff(frame,bgr).mean()))
    return frame,report
