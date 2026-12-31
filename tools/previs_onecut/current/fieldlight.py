"""草原のレンズと粒子。投影位置は出力画素、露光の広がりと光量の上限は1280幅で計算する。"""
import cv2 as cv
import numpy as np

import bodies
import plain
from plain import vec, ease
import plates as p
import powder
import sweep


class Take(plain.Take):
    def coc(self, d):
        # 旧版 sigma と粉塵の屈折計算では 720p の係数と結び付く。
        return super().coc(d)/(p.W/1280)


def envelope(t, tag, width, lamp, exposed=None):
    k = p.W/1280
    y, x = np.where(tag)
    d = float(np.median(t.d[y, x]))
    centre = t.eye + d*(t.rot@np.array([(x.mean()+.5-p.W/2)/t.focal,
                                        (p.H/2-.5-y.mean())/t.focal, -1.]))
    speed = bodies.motion(t, centre)/k
    coc = t.coc(d)*.25
    sigma = tuple(np.clip(np.hypot(speed, coc)+width, .68, 15.))
    matte = tag.astype('f')
    body = plain.blur(matte, *sigma)
    key = plain.blur(matte*t.key, *sigma)
    if exposed is not None:
        # 高速の指や槍先の稜線に、シャッター中央だけの光を残さない。
        ratio = float(ease(bodies.START, bodies.START+6, t.g)*(1.-ease(bodies.END-9, bodies.END, t.g)))
        focused = float(np.clip(np.hypot(speed.max()*.055, coc)+.68, .68, 3.))
        body *= 1.-ratio
        body += plain.blur(exposed[...,0].astype('f'),focused)*(ratio/255.)
        key *= 1.-ratio
        key += plain.blur(exposed[...,1].astype('f'),focused)*(ratio/255.)
    # 輪郭のうち光が入ってくる側の帯と、面の向きで拾うハイライト。
    v = t.rot.T@lamp
    axis = np.array([v[0], -v[1]])
    axis /= max(.01, np.linalg.norm(axis))
    aperture = np.clip(.051*t.focal/d, 2.*k, 16.*k)*axis
    matrix = np.array([[1., 0., -aperture[0]], [0., 1., -aperture[1]]], 'f')
    inner = cv.warpAffine(body, matrix, (p.W,p.H), flags=cv.INTER_LINEAR)
    edge = np.maximum(0., body-inner)
    return body, edge, key, d


def awn(t):
    """逆光の籾と芒。背後の面の影響を避けるため、接近した穂先の面だけを積分。"""
    U,V,blur = bodies.U, bodies.V, plain.blur
    r = int(p.W/1280+.5)
    kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE, (2*r+1,2*r+1))
    m = (t.tag==4).astype('f')
    if not m.any():
        return np.zeros_like(t.bgr), {}
    # 先端に近いほど細く、反対側からの光を良く通す。
    r = t.rot
    height = (float(t.eye[2])+24. + t.d*((U-640.)*float(r[2, 0])/t.focal +
              (360.-V)*float(r[2, 1])/t.focal-float(r[2, 2])))
    flowers = m*ease(.18, .37, height).astype('f')
    edge = np.abs(t.key*2.-1.)
    backlit = blur(flowers*(1.-t.key*.7+.2*(1.-edge)), 1.26)
    seed = cv.dilate(flowers,kernel)
    stage = blur(seed, .95)
    stalk = blur(m, .85)
    # 毛の間の暗い籾を残し、薄い穂先の逆光を受ける面にだけ彩度と輝きを残す。
    lum = t.lum
    light = ease(56., 149., lum)
    spark = ease(1., 38., t.micro)
    golden = ease(12., 54., t.bgr[..., 2]-t.bgr[..., 0])
    window = (stage*.57+backlit*.43)*(.44+.56*golden)
    trans = window*(4.+light*21.+spark*31.)
    back = blur(trans, 3.6)
    delta = ((trans+.27*back)[..., None]*vec(.61, 1.09, 1.29)
             + (stalk*(light*11.+.26*t.micro-4.))[..., None]*vec(.97, 1.02, .96))
    weight = float(ease(731, 753, t.g)*(1.-ease(888, 903, t.g)))
    active = m>.1
    return delta*weight, dict(seed=int(active.sum()), distance=float(np.median(t.d[active])),
                               awns=float(np.mean(trans[active])), head_px=float(np.sum(flowers)))


def animal(t, detail=True):
    mask = t.tag==6
    if not mask.any():
        return np.zeros_like(t.bgr), {}
    lamp = np.array(t.lamps['Actors • sunlight along the coat and shoulder'])
    body, edge, key, d = envelope(t, mask, 1.7, lamp)
    day = 1.-t.low
    r, g, b = t.bgr[..., 2], t.bgr[..., 1], t.bgr[..., 0]
    brown = ease(1., 29., r-b)*ease(179., 55., g)
    # 柔らかい毛の外縁はメッシュの外。色と毛筋が連続している所だけに延長。
    span = float(np.clip(.15*t.focal/d/(p.W/1280), 2., 22.))
    fringe = np.clip(plain.blur(body, span)*1.84-body, 0., 1.)
    coat = np.minimum(1., body+.92*fringe*brown)
    beam = ease(17., 83., t.lum)
    patch = ease(7., 48., t.lum)
    relief = (t.grove*.185+t.micro*.105)*coat
    if not detail:
        relief *= 0.
    tint = ((.65*key+.35*beam*coat)*(6.+10.*patch) +
            (2.5*coat*beam + fringe*brown*8.))
    # 肩口の毛と背を横切る褐色の照り、薄暗い腹に残る青い空の反射。
    f = vec(.62, .98, 1.34)
    day_coat = ((tint+relief)[..., None]*f +
                (coat*(1.-beam))[..., None]*vec(4., .82, -.33))
    # 飛び込む瞬間に毛を淡い色へ飛ばさず、拡大した筋の陰を維持する。
    close = float(ease(885, 922, t.g)*(1.-ease(925, 940, t.g)))
    day_coat *= float(1.-.47*close)
    # 日没時は地平側の縁と、月に濡れる毛の2方向に受光を切り替える。
    gold = vec(.53, .97, 1.68)*(1.-t.night)+vec(1.42, 1.06, .72)*t.night
    shaft = (edge*(17.+22.*beam)+key*9.+coat*(2.4+7.*beam)+relief)
    evening = shaft[..., None]*gold
    delta = day*day_coat+t.low*evening
    return delta, dict(wool=int(mask.sum()), animal_m=d, flank=float(tint[mask].mean()))


def shape(t, particles, target, depth):
    W,H = p.W,p.H
    k = W/1280
    pos, vel, radius, energy = particles
    x, y, d = plain.project(pos, t.g)
    edge = 128.*k
    keep = (d>.13) & (x>-edge) & (x<W+edge) & (y>-edge) & (y<H+edge)
    if not keep.any():
        return 0
    pos, vel = pos[keep], vel[keep]
    x, y, d = x[keep], y[keep], d[keep]
    # 半コマの露光。舞台時計で動く塵と、カメラの引きの両方をサンプル。
    prev = p.read(p.record(t.g-1))['camera']
    nxt = p.read(p.record(t.g+1))['camera']
    lo = prev.get('stage', prev['frame'])
    hi = nxt.get('stage', nxt['frame'])
    x0, y0, _ = plain.project(pos-vel*((t.stage-lo)/30.), t.g-1)
    x1, y1, _ = plain.project(pos+vel*((hi-t.stage)/30.), t.g+1)
    dx, dy = np.clip((x1-x0)*.25, -156.*k, 156.*k), np.clip((y1-y0)*.25, -156.*k, 156.*k)
    iris = np.minimum(11., t.coc(d)*.25)
    a = np.minimum(radius[keep]*t.focal/d/k, 4.)
    sigma = np.sqrt(.48**2+(.62*a)**2+iris**2)
    amount = energy[keep]*np.minimum(1., .56*a*a/sigma**2)
    data = np.stack([x, y, d, dx, dy, sigma*k, amount], axis=1).astype('f')
    powder.engines()[1](W, H, len(data), data, depth, target)
    return int(keep.sum())


def stems(t, ratio=1.):
    g = t.g
    time = (t.stage-560.)/30.
    k = p.W/1280
    mesh = sweep.layout()
    a,b = sweep.animate(time,mesh)
    x0,y0,d0 = plain.project(a,g)
    x1,y1,d1 = plain.project(b,g)
    keep = ((np.minimum(d0,d1)>.32)&(np.maximum(d0,d1)<7.)&
            (np.minimum(x0,x1)<p.W+160.*k)&(np.maximum(x0,x1)>-160.*k)&
            (np.minimum(y0,y1)<p.H+160.*k))
    out = np.zeros((p.H,p.W,4), 'f')
    if not keep.any():
        return out[...,:3], dict(stems=0, film=0.)
    d = .5*(d0[keep]+d1[keep])
    a,b = sweep.animate(time-1./30.,mesh[keep])
    prev_x,prev_y,_ = plain.project((a+b)*.5,g-1)
    a,b = sweep.animate(time+1./30.,mesh[keep])
    next_x,next_y,_ = plain.project((a+b)*.5,g+1)
    vx,vy = (next_x-prev_x)*.25,(next_y-prev_y)*.25
    w = mesh[keep,9]*t.focal/d
    sigma = k*np.sqrt((t.coc(d)*.67)**2+(.72*w/k)**2+2.35)
    amp = ease(7.,3.5,d)*ease(.32,.67,d)*np.minimum(1.7,w/sigma)
    # 粗い広角移動の端は木立を避け、手前にピントが寄る瞬間に見せる。
    amp *= ease(939.,950.,g)*(1.-ease(1048.,1062.,g))
    rows = np.column_stack((x0[keep],y0[keep],x1[keep],y1[keep],vx,vy,d0[keep],d1[keep],
                            sigma,amp,mesh[keep,10:13])).astype('f')
    assert rows.shape[1]==13 and np.isfinite(rows).all()
    sweep.engine()(p.W,p.H,len(rows),rows,t.d,out)
    opacity = 1.-np.exp(-out[...,3]*ratio)
    chroma = out[...,:3]/np.maximum(.001,out[...,3:])
    return (chroma-t.bgr)*opacity[...,None], dict(stems=len(rows), film=float(opacity.mean()),
            fastest=float(np.max(np.hypot(vx,vy))), near_m=float(np.min(d)))


def margin(g, proof):
    # 旧体積の各位置を投影し、露光中の移動と錯乱円の分だけ広げた範囲。
    k = p.W/1280
    boxes = np.zeros((p.H,p.W),'f')
    for item in proof['bounds']:
        center = np.array(item['matrix'])@np.array([-28.,20.,-24.,1.])
        eye,rot,_ = p.camera(g)
        distance = max(.45,min(40.,float(-(center[:3]-eye)@rot[:,2])))
        sx,sy = np.clip(.29*plain.speed(g,distance)+6.,8.,32.)*k
        x,y,u,v = item['box']
        lo,hi = max(0,int(x-sx)),min(p.W,int(u+sx+1))
        top,bottom = max(0,int(y-sy)),min(p.H,int(v+sy+1))
        if hi>lo and bottom>top:
            boxes[top:bottom,lo:hi] = 1.
    return p.blur(boxes,3.6*k)
