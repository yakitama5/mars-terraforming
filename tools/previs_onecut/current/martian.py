"""第1・2・7章共通。retake_v8/finish/space.py の火星地表と空気層を各出力画角で現像する。"""
import cv2
import numpy as np

from space import HEAD, blur, ramp, stock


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
    k = w/1280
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
    fine = blur(y,1.31*k)
    mid = blur(y,4.97*k)
    # 地形の数画素の陰影を通し、縁でのみ空気光が手前の赤を弱める。
    # 地形の遠景も露光時の画角で評価。端数の出る幅では縦横の実倍率を使う。
    low = cv2.resize(y,(w//5,h//5),interpolation=cv2.INTER_AREA)
    wide = cv2.GaussianBlur(low,(0,0),4.7*low.shape[1]/256,sigmaY=4.7*low.shape[0]/144)
    broad = cv2.resize(wide,(w,h),interpolation=cv2.INTER_CUBIC)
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
