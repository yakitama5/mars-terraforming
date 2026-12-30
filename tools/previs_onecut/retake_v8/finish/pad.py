"""塔、散水、氷片、噴流の露光を順に現像する。煙の中に限って月面へ渡す。"""
from functools import lru_cache
from pathlib import Path
import sys

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import clock8 as clk
from clock8 import BASE, OUT, V7, HEAD, EVENTS, COVER, INSIDE, CLEAR, SHIFT, OFFSET
sys.path[:0] = [str(HERE.parent/'pad'), str(BASE/'retake_v7/finish')]
from steam import hardware, depth, tl, stock, composite, ROOT, FIRST, FLIGHT, RISE
import response

DOLLY = OUT/'pad/Inshore02'
STRIKE = OUT/'pad/Strike02'
BANK = ROOT/'Break06'


def ramp(v,a,b):
    t = np.clip((v-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)


def blur(a,s):
    return cv2.GaussianBlur(a,(0,0),s)


def track(bgr,row,q):
    """実メッシュの手前側を拾い、前景側と奥側を別々に積分。空は無限遠。"""
    wet = q>=96.
    d = depth(row,1280,720,hardware() if wet else None)
    c = row['camera']
    focus = float(c['focus_m']*(1.-.157*ramp(q,61.,103.)*(1.-ramp(q,208.,312.))))
    f = float(c['lens_mm'])
    # 広角のまま大判の開口を使ったときの錯乱円。模型から実寸への拡大中は撮影レンズを保つ。
    aperture = f/c['sensor_mm']*.112/1.74
    k = float(ramp(q,24.,67.))
    fg = np.clip((1.-d/focus)/.61,0.,1.)
    far = np.clip((d/focus-1.07)/.98,0.,1.)
    # 霧や水滴が塔を横切る。遮蔽端をなだらかにし、飛沫の細部のコントラストは奪わない。
    inv = np.maximum(d,.01)**-1
    center = 1./max(.03,focus)
    diameter = 1280*f/c['sensor_mm']*aperture*abs(inv-center)
    sigma = np.minimum(2.45,diameter*.25)
    b = bgr.astype('f')
    if k>0.:
        little,large = blur(b,.83),blur(b,2.05)
        width = blur(sigma,2.2)
        a = ramp(width,.18,1.16)
        a *= (1.-.23*far)*k
        soft = little+(large-little)*ramp(width,.91,2.19)[:,:,None]
        b += a[:,:,None]*(soft-b)
    fg,far = blur(fg,3.2),blur(far,3.2)
    y = cv2.cvtColor(b,cv2.COLOR_BGR2GRAY)
    mid = (1.-fg)*(1.-far)
    key = (1.-ramp(y,185.,247.))*ramp(y,9.,57.)
    metal = blur(y,1.08)-blur(y,4.3)
    # 近い支持脚は落とし、主役の金物の稜とノズルを残す。炎の白い芯へは加算しない。
    amount = ramp(q,1.,23.)
    hot = ramp(q,119.,127.)
    level = (-.154*fg+.046*mid)*np.minimum(y,154.)+3.2*far
    level += mid*(.22*metal+.04*(y-blur(y,15.)))
    cool = (6.1*fg+3.38*far-2.95*mid*hot)*ramp(y,5.,77.)
    delta = level[:,:,None]+cool[:,:,None]*np.array([1.,.088,-.71],'f')
    b += amount*key[:,:,None]*delta
    final = np.rint(b).clip(0,255).astype('u1')
    settings = dict(focus_m=focus,pupil_m=aperture,near=float(fg.mean()),mid=float(mid.mean()),
                    far=float(far.mean()),coc_p95_px=float(np.percentile(sigma,95)*4*k),
                    change=float(cv2.absdiff(final,bgr).mean()))
    return final,settings


def stage(p):
    if 219<=p<=223:
        return STRIKE
    if 224<=p<=229:
        return V7/'pad/Flash01'
    return FLIGHT if p<444 else RISE


def capture(g):
    f = g-HEAD[4]
    if g<EVENTS['water']:
        src = DOLLY/f'frames/{f:04}.png'
        row = tl.read(src.with_suffix('.json'))
        assert row['cut8']['G']==g and tl.sha(src)==row['sha256']
        q = row['cut8']['projected']
        assert q==clk.approach(f)
        base = stock.finish(tl.get(src),5,round(q))
        return base,row,q,dict(take=DOLLY.name,input=src,sha=row['sha256'],clock=row['cut8'])
    p = clk.physical(g)
    q = p-99
    folder = stage(p)
    src = folder/f'prints/{q:04}.png'
    log = tl.read(src.with_suffix('.json'))
    raw = folder/f'frames/{p:04}.json'
    assert log['record']==tl.sha(raw) and log['sha256']==tl.sha(src)
    row = tl.read(raw)
    assert row['frame']==p and row['screening']['frame']==q
    if p>=403:
        assert log['scatter']==0. and log['atmosphere']['peak_jet']==0.
        assert log['atmosphere']['embers']['count']==0
    return tl.get(src),row,q,dict(take=folder.name,input=src,sha=log['sha256'],p=p,
             ice=log['ice'],height=log['sim'][0],pressure=log['thrust'])


@lru_cache
def steam():
    entries = tl.read(BANK/'summary.json')['frames']
    assert [r['G'] for r in entries]==list(range(FIRST,CLEAR))
    assert all(r['subframes']==3 and r['width']==1280 for r in entries)
    return {r['G']:r for r in entries}


def project(g):
    assert HEAD[4]<g<CLEAR
    if g<COVER:
        bgr,row,q,data = capture(g)
        bgr,data['glass'] = track(bgr,row,q)
        curve = min(2273,HEAD[4]+q)
    elif g<=INSIDE:
        bgr,curve,data = None,2279,dict(take=BANK.name)
    else:
        key = g+SHIFT
        from space import raw
        bgr,data = raw(6,g-HEAD[5])
        curve = key
    if g>=FIRST:
        r = steam()[g]
        file = BANK/f'{g:04}.npy'
        assert r['sha256']==tl.sha(file)
        pure = COVER<=g<=INSIDE
        if pure:
            assert bgr is None and r['minimum']>.998
        layer = np.load(file,mmap_mode='r')
        bgr = composite(bgr,layer,g)
        data.update(steam=r['sha256'],opacity=r['mean'],pure=pure,lanes=r['lanes'])
    return response.transform(bgr,curve),data
