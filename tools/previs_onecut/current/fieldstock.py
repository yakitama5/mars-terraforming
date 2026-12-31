"""第2章の草原と第3章の昇る月。生の3D露光から薄雲と現像の手前まで。"""
from contextlib import ExitStack
import cv2 as cv
import numpy as np

from cues import leaf_start
from received import BASE, expose, require
import skies
from skies import anchor, loft, nightfall, sizes, stock
import air
import tone
import grass_entry
import grass_exit
import leaf_dof
from timeline import film

cv.setNumThreads(1)


def join(x, y, weight):
    if weight <= 0.:
        return x
    if weight >= 1.:
        return y
    value = stock.LIGHT[x]*(1.-weight)+stock.LIGHT[y]*weight
    return np.rint(255*stock.kit.display(value,stock.kit.VIEW)).clip(0,255).astype("u1")


def leaf(g, name, width, notes):
    lens = leaf_dof.Leaf()
    previous = None
    notes["flow"] = []
    for i in range(leaf_start(g), g+1):
        sources = notes if i == g else {}
        image, _, _ = expose(i, name, width, sources)
        f = i-360
        if i <= 738:
            ref, _, _ = expose(i, name, width, sources, "final01")
            path = BASE/sources["final01"]["image"]
        def old(s, n):
            require(s == 2 and n == f and i <= 738, i)
            return path
        def get(p):
            require(p == path and i <= 738, p)
            return ref
        with sizes(grass_entry, old=old, get=get), sizes(leaf_dof, old=old, get=get):
            field = (grass_entry.estimate(image) if previous is None else
                     grass_entry.transport(previous, image, field))
            adjusted, _ = lens.one(image, f, field)
        if i < g:
            notes["flow"].append(dict(G=i, images=sources))
        previous = image
    return adjusted


def early(image, f):
    h, w = image.shape[:2]
    if w == 1280:
        return anchor.early(image, f)
    # 夕方、以前の山間の雲の代わりに、その位置に合わせた新しい3D雲を積分する。
    k = w/1280
    sw, sh = w//2, h//2
    cam, focal, *_ = anchor.source(3, f)
    focal *= k
    eye, rot = cam[:3,3], cam[:3,:3]
    directions = rot@np.array([[(1-w/2)/focal,2/focal,0],[(h/2-1)/focal,0,-2/focal],[-1,0,0]])
    inv = np.linalg.inv(anchor.data(3,f)["sky"]["matrices"][1])
    start = inv[:3,:3]@eye+inv[:3,3]
    step = inv[:3,:3]@directions
    ray = np.r_[start,step.T.ravel(),-17.+2100*.003,1./(.044*2100),3.22/3.06,
                directions.T.ravel(),eye[2]].astype("f")
    def collect(grid):
        layer = np.zeros((sh,sw,4),"f")
        anchor.clouds.tracer()(sw,sh,grid,ray,layer)
        return layer
    new, old = collect(anchor.valley_grid()), collect(anchor.clouds.grid(1,True))
    v,u = np.ogrid[:sh,:sw]
    dx = step[:,0,None,None]+step[:,1,None,None]*u+step[:,2,None,None]*v
    plane = (start[0]-start[1]*dx[0]/dx[1]).astype("f")
    cut = anchor.smoothstep(-35,56,plane)*(1.-anchor.smoothstep(288,359,plane))
    cover = anchor.smoothstep(.0002,.025,np.maximum(old[:,:,0],new[:,:,0]))
    d = round(2*k)*2+1
    mask = cut*cv.dilate(cover,np.ones((d,d),"u1"))
    if not mask.any():
        return image
    def up(a, sigma):
        return anchor.blur(cv.resize(a,(w,h)),sigma*k)
    weight = up(mask,2.55)
    v,u = np.ogrid[:h,:w]
    x = (u.astype("f")+.5-w/2)/float(focal)
    y = (h/2-v.astype("f")-.5)/float(focal)
    alt = ((rot[2,0]*x+rot[2,1]*y-rot[2,2])/np.sqrt(1+x*x+y*y)).astype("f")
    s = max(.72,anchor.source(3,f)[6]/133)
    opacity = up(1.-np.exp(-new[:,:,0]),.93*s)
    light = up(new[:,:,1],1.03*s)
    light += .36*(light-anchor.blur(light,5.9*s*k))
    t = anchor.ease(32,62,f)
    tint = np.array([.44+.716*t,.72+.116*t,1.-.353*t],"f")
    lum = np.maximum(0,light)*(.29+.16*(1-t))+.007*opacity
    result = anchor.twilight(f,alt)*(1.-.86*opacity[:,:,None])+lum[:,:,None]*tint
    before = anchor.LIGHT[image]
    noise = np.random.default_rng(414).uniform(-.56,.56,size=(h,w)).astype("f")
    with sizes(anchor, dither=lambda: noise-anchor.blur(noise,1.35)):
        return anchor.encode(before+(result-before)*weight[:,:,None],weight)


def negative(g, name, width, notes, moon):
    require(361 <= g <= 1212, g)
    c, f = (2, g-360) if g <= 1084 else (3, g-1084)
    def alternative(take):
        return expose(g, name, width, notes, take)[0]
    raw = (leaf(g, name, width, notes) if leaf_start(g) == 731
           else expose(g, name, width, notes)[0])
    if 546 <= g <= 577:
        u = film.smooth(f,185,218)
        raw = cv.addWeighted(raw,1.-u,alternative("final02"),u,0.)
    if 1067 <= g <= 1081:
        raw = join(raw, alternative("orchard38F"), grass_exit.factor(f))
    image = skies.emulsion(g, raw) if c == 3 else stock.finish(raw,c,f)
    if 578 <= g <= 599:
        alt = stock.finish(alternative("final02"),2,f)
        t = min(1.,max(0.,(g-577)/23))
        w = t**3*(10.-15.*t+6.*t*t)
        image = cv.addWeighted(alt,1.-w,image,w,0.)
    if 917 <= g <= 922:
        image = join(stock.finish(alternative("masterV6_01"),2,f),image,film.smooth(f,557,563))
    if 1181 <= g <= 1186:
        image = join(skies.emulsion(g, alternative("final01")),image,1.-film.smooth(f,96,103))
    if 1116 <= g <= 1195 and (width > 1280 or g < 1181):
        image = early(image, f)
    if g >= 1181:
        tex, sample, receipt = moon
        notes["moon"] = receipt
        image = skies.sky(g, tex, sample, image)
    return image


def cover(g,terrain):
    # 加速度込みの0.5フレーム中央露光で稜線を積分する。
    H,W,V = tone.H,tone.W,tone.V
    k = W/1280
    before,now,future=terrain
    speed=.5*(future-before)
    accel=before+future-2*now
    m=np.zeros((H,W),'f')
    for t in np.linspace(-.225,.225,10):
        y=now+speed*float(t)+.5*float(t*t)*accel
        m+=.1*tone.ramp(-.76*k,1.41*k,y[None,:]-V)
    return tone.blur(m,.46+min(.57,abs(g-1151)*.011))


def shelter(bgr):
    # 草原の稜線より手前にいる獣、人、槍先、木。逆光の縁と被写体ブレを含めて保護。
    size = 2*int(2*tone.W/1280+.5)+1
    ramp = tone.ramp
    b,g,r=cv.split(bgr.astype('f'))
    sky=ramp(13.,63.,b-r)*ramp(3.,24.,b-g)*ramp(93.,157.,b)
    interior=cv.erode(sky,cv.getStructuringElement(cv.MORPH_ELLIPSE,(size,size)))
    return np.minimum(sky,tone.blur(interior,1.55))


def moon_mask(f):
    # 非対称な離軸投影。カメラから月の球体に接する光線の内積で求める。
    W,H,U,V = tone.W,tone.H,tone.U,tone.V
    sky=anchor.data(3,f)['sky']
    eye,rot,lens,_=tone.view(f+1084)
    delta=np.array(sky['center'])-eye
    distance=np.linalg.norm(delta)
    axis=(rot.T@delta/distance).astype('f')
    x,y=(U-W/2)/float(lens),(H/2-V)/float(lens)
    cos=(x*axis[0]+y*axis[1]-axis[2])/np.sqrt(1.+x*x+y*y)
    angle=np.arccos(np.clip(cos,-1.,1.))
    border=(angle-float(np.arcsin(sky['radius']/distance)))*float(lens)
    border /= W/1280
    return 1.-tone.ramp(.18,2.61,border),np.exp(-np.square(border/13.))


def old_clouds(f):
    # V6の谷に立つ3D雲も同一の視線で積分する。古い夕空を雲ごと再利用しない。
    H,W = tone.H,tone.W
    h,w = H//2,W//2
    clouds, blur = tone.clouds, tone.blur
    raw,alt,_=clouds.integrate(3,f,w,h,True)
    cam,_,*_=anchor.source(3,f)
    eye=cam[:3,3]
    rays=tone.directions(f+1084,w)[3:].reshape(3,3).T
    inv=np.linalg.inv(anchor.data(3,f)['sky']['matrices'][1])
    origin=inv[:3,:3]@eye+inv[:3,3]
    dirs=inv[:3,:3]@rays
    ray=np.r_[origin,dirs.T.ravel(),-17.+2100*.003,1./(.044*2100),3.22/3.06,
              rays.T.ravel(),eye[2]].astype('f')
    valley=np.zeros((h,w,4),'f')
    clouds.tracer()(w,h,anchor.valley_grid(),ray,valley)
    # 近い雲から順に多重散乱による放射輝度と通過光を別々に積算する。
    trans=np.ones((h,w),'f')
    energy=np.zeros_like(trans)
    for p,k in zip((raw[0],valley,alt[1],raw[3],raw[4]),(.18,.24,.102,.17,.168)):
        energy+=trans*p[:,:,1]*k
        trans*=np.exp(-p[:,:,0])
    size=max(.81,anchor.source(3,f)[6]/133.)
    opacity=blur(cv.resize(1.-trans,(W,H)),1.12*size)
    lamp=blur(cv.resize(energy,(W,H)),1.19*size)
    lamp+=.19*(lamp-blur(lamp,5.74*size))
    return opacity,np.maximum(lamp,0.)


def air_pass(g, image, jobs):
    """厚い積雲を手前から重ね、遠景の雲と稜線を投影。カメラ単位のキャッシュは画寸ごとに分離。"""
    if g not in air.RANGE and g < 1113:
        return image
    h,w = image.shape[:2]
    k = w/1280
    dims = dict(W=w, H=h)
    v,u = [x.astype("f")+.5 for x in np.ogrid[:h,:w]]
    low = round(864*k/16)*16
    with ExitStack() as stack:
        if g in air.RANGE:
            stack.enter_context(sizes(air, **dims, LOW=low, HIGH=low*9//16))
            water, ridge = air.samples(g,jobs)
            clouds = water.astype("f2").astype("f")
            def get(take, frame):
                require(frame == g and take == air.TAKE, g)
                return clouds, ridge
            stack.enter_context(sizes(tone, **dims, U=u, V=v, get=get, cover=cover, shelter=shelter,
                                      moon_mask=moon_mask, old_clouds=old_clouds,
                                      blur=lambda a,s: anchor.blur(a,s*k)))
            image, _ = tone.develop(image,g)
        if g >= 1113:
            rot, focal, disk = loft.sky(g)
            dw,dh = w*3//4,h*3//4
            field = np.zeros((dh,dw,3),"f")
            with sizes(loft, DW=dw, DH=dh):
                rays = loft.lookup(g)[0]
                loft.engine()(dw,dh,rays,(g-1208.)/30.,1.-anchor.ease(1118,1162,g),jobs,field)
            cam = skies.SimpleNamespace(sky=lambda _: (rot,focal*k,[x*k for x in disk]))
            extra = {"get":get, "cover":cover} if g in air.RANGE else {}
            with sizes(nightfall, **dims,U=u,V=v,loft=cam,blur=lambda a,s: anchor.blur(a,s*k),**extra):
                image, _ = nightfall.develop(image,g,field.astype("f2").astype("f"))
    return image


def clear_cache():
    air.view.cache_clear()
    air.silhouette.cache_clear()


def develop(g, name, width, notes, moon, jobs):
    base = negative(g, name, width, notes, moon)
    mid = air_pass(g, base, jobs)
    surround = skies.response.surround
    def contrast(y):
        if width == 1280:
            return surround(y)
        small = cv.resize(y,(1280,720),interpolation=cv.INTER_AREA)
        return cv.resize(surround(small),(width,width*9//16),interpolation=cv.INTER_CUBIC)
    with sizes(skies.response, surround=contrast):
        return skies.response.transform(mid,g)
