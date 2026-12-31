"""撮影済み RGBA の現像。空は V8 の投影に合わせ、月面の影は Cycles で決める。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import math
from pathlib import Path
import re
import sys

import cv2 as cv
import numpy as np
from clock9 import (CUT, LAST, START, OUT, OLD, BASE, HERE, check, load, save, sha,
                    blend, smooth, ease, frames, cut_frame)

cv.setNumThreads(1)


def fade(a, b, x):
    k = np.clip((x-a)/(b-a), 0., 1.)
    return k*k*(3.-2.*k)


def blur(img, sigma):
    return cv.GaussianBlur(img, (0,0), sigma) if sigma > .16 else img


def mix(a, b, v):
    return a+(b-a)*v


def mat(a):
    return np.asarray(a, "f")


def read(path):
    img = cv.imread(str(path), cv.IMREAD_UNCHANGED)
    check(img is not None, str(path))
    return img


@lru_cache(maxsize=8)
def old(g, base, width):
    path = base/f"{g:04}.png"
    img = read(path)
    check(img.dtype==np.uint8 and img.shape==(width*9//16, width, 3),
          f"空の原画は{width}×{width*9//16}のRGBが必要です {path}")
    return img


@lru_cache(maxsize=192)
def lens(g):
    return load(OLD/f"landscape/shore/{g:04}.json")["disk"]


@lru_cache(maxsize=4)
def pixels(width):
    y,x = np.ogrid[:width*9//16,:width]
    return (x.astype("f")+.5)*(1280./width), (y.astype("f")+.5)*(1280./width)


def to_frame(index, disk, width, background=None, *, empty=False):
    # 同じ視線方向を V8 の空から引く。月球と雲の位置を別々に動かさない。
    if width<1280:
        return cv.resize(to_frame(index,disk,1280,background,empty=empty),(width,width*9//16),interpolation=cv.INTER_AREA)
    x, y, r = lens(index)
    px, py, radius = disk
    k = r/radius
    mat6 = np.array([[k*1280/width,0.,x+(.5*1280/width-px)*k-.5],
                     [0.,k*1280/width,y+(.5*1280/width-py)*k-.5]],"f")
    # 画面上の座標はカメラの基準幅1280で記録する。再撮影された空も同じ画角。
    base = BASE if background is None else background
    check(width<=1280 or background is not None,
          "01・08の背景は同じ幅で撮った旧GのRGB原画を --background で指定。試験のみ --reference-sky")
    source_width = 1280 if base==BASE else width
    if source_width != 1280:
        mat6 = np.array([[k,0.,(x-px*k)*source_width/1280.+.5*(k-1.)],
                         [0.,k,(y-py*k)*source_width/1280.+.5*(k-1.)]], "f")
    source = open_air(source_width) if empty else old(index,base,source_width)
    return cv.warpAffine(source,mat6,(width,width*9//16),
                         flags=cv.INTER_CUBIC|cv.WARP_INVERSE_MAP,borderMode=cv.BORDER_REFLECT_101)


def atmosphere(g, disk, width, background=None):
    # 厚い雲の通過後から薄い層を拾い、最後の12コマで旧版と同じ風速へ。
    delta = LAST+1-g
    if delta <= 12:
        at = 1231.-delta
    else:
        at = 1219.-6.*(1.-math.exp((12.-delta)/6.))
    a = int(at)
    first = to_frame(a, disk, width, background).astype("f")
    return first if at == a else mix(first, to_frame(a+1, disk, width, background), at-a)


@lru_cache(maxsize=1)
def veil():
    rng = np.random.default_rng(1642)
    haze = np.zeros((980,1280),"f")
    for i in range(6):
        tile = rng.standard_normal((14<<i, 7<<i),dtype="f")
        haze += cv.resize(tile,(1280,980),interpolation=cv.INTER_CUBIC)*(.45*.67**i)
    rim = 110
    approach = np.linspace(0.,1.,rim,dtype='f')[None,:]
    haze[:,:rim] = mix(haze[:,-rim:],haze[:,:rim],approach)
    haze = haze[:,:-rim]
    haze[:rim] = mix(haze[-rim:],haze[:rim],approach.T)
    return blur(haze[:-rim],1.47)


def moonlight(image,w,info,clouds):
    # 近景合焦。月径は実画角から決め、光軸の消失点に置く。露光中は空と同じ方向へ流れる。
    moon=info.get("moon")
    if not moon:
        return image
    u,v,r=moon["disk"]
    x,y=pixels(w)
    px,py=x-u,y-v
    dx,dy=moon["motion"]
    rr=px*px+py*py
    # 手前の低い雲と、その向こうの薄雲の厚み。透過光と縁で散る光を別に積算する。
    tau=np.clip(clouds["cover"],0.,1.)
    veil=np.clip(clouds["low"],0.,1.)
    down=(1.-veil)*np.exp(-.73*tau)
    edge=3.86*veil*(1.-veil)+.92*tau*(1.-veil)
    dense=.189+.32*down+1.82*edge
    halo=0.27*np.exp(-rr/(2.*(r*6.6)**2))+.21*np.exp(-rr/(2.*(r*12.)**2))+.081*np.exp(-rr/(2.*(r*25.)**2))
    soft=blur(halo*dense*0.63,(3.5+.23*r)*w/1280.)
    light=image+soft[...,None]*mat([113.,102.,91.])
    if u-r*10.>1280. or v+r*10.<0.:
        return light
    d=max(.001,info["focus"]-.001*info["lens"])
    blur_px=.226*info["lens"]**2/(1000.*d*info["fstop"])*1280./36.
    # 低い層雲越しには、星に見える芯を作らず、雲底に淡い月光を残す。
    width=math.hypot(blur_px,2.05*r)
    k=w/1280.
    pad=math.ceil((r+abs(dx)+abs(dy)+5.*width)*k)
    i,j=round(u*k),round(v*k)
    a,b=max(i-pad,0),min(i+pad,w)
    low,high=max(j-pad,0),min(j+pad,len(image))
    if b<=a or high<=low:
        return light
    core=np.zeros((high-low,b-a),"f")
    for t in np.linspace(-.5,.5,11).tolist():
        xp=px[:,a:b]-t*dx
        yp=py[low:high]-t*dy
        m=fade(r+.65,r-.65,np.hypot(xp,yp))*fade(-1.,1.,xp-.21*yp)
        core+=m/11.
    light[low:high,a:b]+=blur(core*down[low:high,a:b],width*k)[...,None]*mat([358.,337.,316.])*.362
    return light


def fog_bank(view, w, time, clouds):
    # 窓台の下から海霧が上がり、遠い雲の下端と水平線を隠す。
    # 雲形は方角と仰角から求める。窓台に対して雲の座標をロールさせない。
    from weather import library, directions
    n = min(w,16*math.ceil(.491*max(1280,w)/16))
    ray = directions(view,n).reshape(4,3)
    ray[0] += [-1717.,-1308.,-386.]
    # 観測室の下の霧に向けて照準を下げ、低い層にも厚く積む。
    ray[1:,2] = ray[1:,2]*1.45+ray[1:,0]*.184+ray[1:,1]*.214
    layer = np.zeros((n*9//16,n,2),'f')
    library().banks(n,len(layer),ray,time,4,layer)
    mist, silver = cv.split(cv.resize(layer,(w,w*9//16),interpolation=cv.INTER_CUBIC))
    o,d,u,v = directions(view,w).reshape(4,3)
    py,px=np.ogrid[0:w*9//16,0:w]
    x,y,z=[(d[j]+px*u[j]+py*v[j]).astype('f') for j in range(3)]
    elev=z/np.sqrt(x*x+y*y+z*z)
    rad=.67+.33*np.exp(-((elev-.01)/.074)**2)
    veil=fade(-.124,.037,elev)*.86+.14
    fog=mat([36.,24.,14.])+rad[...,None]*mat([21.,16.,11.])
    fog -= (mist*veil)[...,None]*mat([26.,18.,12.])
    fog += (silver*veil)[...,None]*mat([68.,61.,53.])
    fog += (rad*veil*(1.-mist))[...,None]*mat([8.,7.,6.])
    return fog, fade(.177,.049,elev)*(1.-.963*np.clip(clouds['low'],0.,1.))


def scope_sky(g, width, info):
    # 地平線近くの月側の雲。手前の紙から接眼部へ向き直ると視差で窓枠を抜ける。
    from weather import sea_sky
    view = info["view"].copy()
    a = math.radians(-58.)
    turn = np.array([[math.cos(a),-math.sin(a),0.],[math.sin(a),math.cos(a),0.],[0.,0.,1.]])
    view["rotation"]=(turn@np.asarray(view["rotation"]).reshape(3,3)).ravel()
    clouds={}
    sky = sea_sky(view,width,26.+(g-1891)/30.,soft=False,clouds=clouds)
    # 合焦距離の短い筒に近づくにつれ、遠くの雲はぼけていく。
    high = np.clip(.24+.55*clouds["high"]+.32*clouds["upper"],.0,1.2)
    lower = np.clip(clouds["scattered"]+.138*high,0.,.68)
    sky += (high*.26+lower*.52)[...,None]*mat([31.,22.,16.])
    fog, fraction = fog_bank(view,width,26.+(g-1891)/30.,clouds)
    sky = mix(sky,fog,fraction[...,None])
    sky = blur(sky,(0.84+5.5*smooth(1965.,2006.,g))*width/1280.)
    edge = fade(34.,84.,sky[...,1:2])
    return moonlight(sky*(.929+.613*edge),width,info,clouds)


def glint(image, u, v, spread, power):
    # 投影した光軸上の反射。口径に合わせ主光、かぶり、微弱な散乱を分ける。
    x,y = pixels(image.shape[1])
    d = ((x-u)**2+(y-v)**2)/(spread*spread)
    value = (1.045*np.exp(-d*.84)+.126*np.exp(-d*.113)+.035*np.exp(-d*.009))
    return image + value[...,None]*mat([259.,245.,227.])*power


@lru_cache(maxsize=1)
def open_air(width):
    # 同じセンサーで旧G1213の雲を再計算。作業用のライブラリは撮影ごとの一時領域へ置く。
    sys.path.insert(0, str(HERE.parent/"current"))
    try:
        import skies
    finally:
        sys.path.remove(str(HERE.parent/"current"))
    frame = skies.bare_air(width, OUT)
    check(frame.shape == (width*9//16, width, 3) and frame.dtype == np.uint8, "月を外した雲の画寸")
    return frame


def eyepiece(g,w,rim,relief,u,v,radius):
    # 孔の内縁の反射も月面像も同じ倍率で変化。G2010/2011で露出を切り替えない。
    check(rim.shape==relief.shape==(w*9//16,w,3),f"接眼内の月面と前後の画角 G{g}")
    x,y = pixels(w)
    pupil = fade(.957,.832,np.hypot(x-u,y-v)/radius)
    # 接眼部の内側に残る光を追い、06では光点以外の地形を見せない。
    # 観測者の顔で灯が遮られ、07で視野が開き、同じ場所に山頂の形が結ぶ。
    distance = np.hypot(x-u,y-v)
    flag = smooth(1996.,2006.,g)*fade(.987,.911,distance/radius)
    rim = rim*(1.-flag[...,None])
    open_field = smooth(2010.,2024.5,g)
    aperture = fade(37.,15.,distance)
    point = .217*smooth(1999.,2011.,g)
    image = mix(rim,blur(relief,(1.-open_field)*4.4*w/1280.),
                ((open_field+(1.-open_field)*point*aperture)*pupil)[...,None])
    power = smooth(1987.,2001.,g)*(1.-smooth(2009.,2022.,g))
    return glint(image,u,v,2.45+.015*min(radius,710.),power)


def indirect(rgb):
    # 太陽が届かない斜面で、1画素だけ突出した間接光を周囲の階調へ戻す。
    # 連続する稜線や星のような白い頂、光る側の細部は保つ。
    y = np.ascontiguousarray(rgb[:,:,1])
    mid = cv.medianBlur(y,3)
    high = cv.dilate(y,np.ones((3,3),"uint8"))
    mask = fade(7.,13.,y-mid)*fade(31.,16.,mid)*fade(83.,59.,high)
    first = mix(rgb, cv.medianBlur(rgb,3), mask[:,:,None])
    # 小さな間接光が集まった所では、1点を取り除いた後にも隣の輝点が残る。
    # 昼の地形や光る主峰にかからない暗部だけを、画素単位で平均する。
    y = np.ascontiguousarray(first[:,:,1])
    near = cv.dilate(y,np.ones((3,3),"uint8"))
    pale = fade(70.,47.,near)*fade(39.,23.,mid)
    result = mix(first, blur(first,.866), pale[:,:,None])
    # 谷の両縁が接する所の鋭い黒は維持し、暗部に残る単独の輝点だけを軽く抑える。
    floor = cv.medianBlur(result,3)
    stray = fade(5.,9.,result[:,:,1]-floor[:,:,1])*pale
    return mix(result, floor, (.72*stray)[:,:,None])


def observe(take, g, rgba, info, background=None):
    h,w = rgba.shape[:2]
    rgb, alpha = rgba[:,:,:3], rgba[:,:,3:]/255.
    x,y = pixels(w)
    if g < START[5]:
        return rgb
    if g < START[6]:
        u, v, _ = info["pupil"]
        radius = info["radius"]
        image = mix(scope_sky(g,w,info),rgb,alpha) if alpha.min()<1. else rgb
        # 観測者が近づくにつれ机からの映り込みは暗くなる。金具の縁にはかけない。
        if g >= 1979:
            field = fade(.933,.731,np.hypot(x-u,y-v)/radius)
            image *= (1.-0.79*smooth(1979.,1992.,g)*field)[...,None]
            # 観測者が灯りを遮る。金具とガラスを同じ時計で、瞳の像が開く前に沈める。
            image *= smooth(2012.,1991.,g)
        # 瞳の内側にだけ月を結像させる。縁は次のカットで画外へ。
        if g >= 2000:
            objective = take/"objective"
            path = objective/f"raw/{g}.png"
            shot = load(objective/f"camera/{g}.json")
            check(shot["G"]==g and shot["raw"]==sha(path),"接眼内の月面")
            near = read(path)[:,:,:3].astype("f")*mat([1.018,.996,.963])
            image = eyepiece(g,w,image,near,u,v,radius)
        elif g >= 1988:
            image = glint(image, u,v, 2.45+.015*radius,smooth(1987.,2001.,g))
        return image
    if 2027 < g < 2440:
        amount = smooth(2027.,2054.,g)*smooth(2440.,2390.,g)
        rgb = mix(rgb,indirect(rgb),amount)
    # 斜光が斜長岩に乗ったら絞りを送り、白い稜線の中間調を残す。
    if 2110 < g < 2317:
        stops = smooth(2110.,2137.,g)*smooth(2317.,2284.,g)
        y0 = rgb[:,:,1:2]
        rgb = rgb*(1.-stops*.093*fade(153.,228.,y0))
    if g < 2281:
        image = rgb*mat([1.018,.996,.963])
        if g < 2027:
            d = g-2010
            lens = read(take/"raw/2010.png")[:,:,:3]
            last_card = load(take/"camera/2010.json")
            check(lens.shape==image.shape and last_card["raw"]==sha(take/"raw/2010.png"),
                  "接眼ガラスの縁には同じ解像度のG2010が必要です")
            last = last_card["camera"]
            growing = math.exp(-.0558*d-.0107*d*smooth(0.,7.,d))
            a = np.array([[growing,0.,(1.-growing)*.4*w],
                          [0.,growing,(1.-growing)*.5*h]],"f")
            rim = cv.warpAffine(lens, a, (w,h), flags=cv.INTER_CUBIC|cv.WARP_INVERSE_MAP)
            image = eyepiece(g,w,rim.astype("f")*smooth(2012.,1991.,g),image,512.,360.,last["radius"]/growing)
        return image
    disk = info["disk"]
    near = rgb*mat([1.018,.996,.963])
    # 明るい外斜面が開く間、白い砂の階調を残す。
    hold = smooth(2280.,2315.,g)*smooth(2415.,2380.,g)
    if hold:
        luma = near[:,:,1:2]
        shoulder = fade(88.,147.,luma)*(.051+.034*fade(212.,160.,luma))
        near *= 1.-hold*shoulder*fade(217.,163.,luma)
    if g < 2352:
        return near
    u,v,r = disk
    check(x.shape==(1,w) and y.shape==(h,1),"月面と空の投影軸")
    dist = np.hypot(x-u,y-v)
    plate = atmosphere(g,disk,w,background)
    # 前景を通して見える恒星は夜霧に隠れる。月を離れる頃には元の夜空に戻す。
    scale = w/1280.
    if g<2535:
        diffuse = blur(plate,3.1*scale)
        high = fade(4.6,14.,plate[:,:,1]-diffuse[:,:,1])
        cover = fade(r+16.,r+34.,dist)*smooth(2535.,2483.,g)
        plate = mix(plate,blur(plate,6.*scale),(high*cover)[...,None])
    # 満ちるにつれて同じ正射影で撮った月の海と高地の反射率を先に戻す。
    # 昼の側だけに限り、夜と昼の境のクレーターに白い月を先回りさせない。
    light = smooth(2367.,2498.,g)*smooth(2531.,2507.,g)
    if light:
        pole = fade(r-2.,r-11.,dist)
        side = fade(47.,134.,near[:,:,1])
        minerals = np.clip(plate[:,:,1]-172.,-113.,44.)
        near += (.419*light*minerals*side*pole)[...,None]*mat([.943,.992,1.])
    # 右の縁、次に月面の模様。上弦の暗部は日が当たるまで保つ。
    sky = smooth(2352.,2450.,g)
    daylight = .87*smooth(2403.,2516.,g)+.13*smooth(2500.,2559.,g)
    outside = fade(r-2.,r+2.,dist)
    # 月の手前を通る散乱光は、影の側では空と同程度。元の満月の明るい縁が
    # 夜側に先に出ないよう、透過部分にもマスク済みの空を置く。
    if g<2478:
        # ここで使う雲の時計は旧G1213との差が0.001コマ未満。同じ月速と画角で雲だけも投影。
        air = to_frame(1213,disk,w,background,empty=True).astype("f")
        foreground = mix(air,plate,fade(1.07*r,1.34*r,dist)[...,None])
        # 低い雲は月面より手前にある。地球照は薄明に消え、影で雲の筋を切らない。
        phase = smooth(2366.,2411.,g)
        night = fade(86.,16.,near[:,:,1:2])
        near *= 1.-.782*phase*night
        bounce = 9.4*smooth(2352.,2373.,g)*smooth(2409.,2375.,g)
        cover_y = sky*smooth(2478.,2452.,g)
        ambient = np.hypot(foreground*cover_y,mat([1.11,1.,.91])*bounce)
        # 暗い地形の前にも雲の散乱光が残る。月の反射がそれを上回る所は海の濃淡を残す。
        near = np.sqrt(np.hypot(near*near,ambient*ambient))
        exterior = near*alpha + foreground*sky*(1.-alpha)
        exterior = mix(exterior,plate,(smooth(2452.,2478.,g)*outside)[...,None])
    else:
        exterior = mix(near*alpha+plate*(1.-alpha),plate,outside[...,None])
    # 元の満月像は朝日の回った部分から見せる。夜側の外縁に先に線を引かない。
    if 0. < daylight and g < 2478:
        incidence = fade(27.,103.,rgb[:,:,1])
        clear_sky = fade(1.07*r,1.34*r,dist)
        daylight *= (1.-smooth(2478.,2441.,g)*(1.-incidence)*(1.-clear_sky))[...,None]
    if 2399 < g < 2517:
        # 低い太陽で造形された起伏は既存月面への移行中も見失わない。
        detail = exterior - blur(exterior,1.46*w/1280.)
        exterior += .56*detail*smooth(2399.,2434.,g)*smooth(2517.,2492.,g)
    # 大気を通るときだけ縁に沿って細く光が散る。
    if 2352<g<2517:
        haze = smooth(2352.,2396.,g)*smooth(2517.,2467.,g)
        lit = fade(41.,117.,blur(rgb[:,:,1],4.5*scale))
        ring = fade(17.,5.,np.abs(dist-r))*haze*lit
        exterior = mix(exterior,blur(exterior,1.61*scale),(.51*ring)[...,None])
    image = mix(exterior,plate,daylight)
    # 満ちた円盤の前を風下へ流れる薄層。月と同じ角度単位で縮め、雲だけが横切る。
    if g > 2446:
        q = (g-2496.)/30.
        dx = (x-u)/r
        dy = (y-v)/r+dx*.3
        a,b = np.broadcast_arrays(155.*dx-72.*q+480., 237.*dy+144.*q+352.)
        fog = cv.remap(veil(),a,b,cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
        # 主層と同じ右上へ流す。月の前では透過率を下げ、輪郭のすぐ外は散乱で明るくする。
        lane=dy+.606*q-.082+.231*fog+.053*np.sin(4.*dx-1.81*q)
        crossing=np.exp(-np.square(lane)/.056)+.54*np.exp(-np.square(lane+.31+.071*fog)/.018)
        # 上空の風に崩れる二筋の薄雲。縁の外でも密度を急に変えない。
        tendril=cv.remap(veil(),2.21*a+98.,2.43*b-59.,cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
        crossing+=.51*np.exp(-np.square(lane-.31+.163*tendril)/.027)
        density=crossing*(.054+.293*fade(-.298,.606,fog+.31*tendril))*smooth(2446.,2487.,g)*smooth(2538.,2506.,g)
        density=blur(density,2.57*scale)
        density*=1.+.238*smooth(2466.,2489.,g)*smooth(2523.,2506.,g)
        corona=np.exp(-np.square((dist-r)/(.29*r)))
        light=mat([117.,103.,86.])+corona[...,None]*mat([39.,35.,32.])
        image=mix(image,light,density[...,None])
    return image


def process(take, dest, g, background=None):
    path = take/f"raw/{g:04}.png"
    card = load(take/f"camera/{g:04}.json")
    check(card["G"]==g and card["raw"]==sha(path),f"撮影票 G{g}")
    rgba = read(path).astype("f")
    h,w,c = rgba.shape
    check(c==4 and h*16==w*9 and card['stamp']['width']==w, path.name)
    cut,f = cut_frame(g)
    if cut >= 5:
        image = observe(take,g,rgba,card['camera'],background)
    else:
        from departure import voyage
        image = voyage(take,g,rgba,card['camera'],background)
    # 室内はごく薄い周辺減光。宇宙と既存の雲は素通しにする。
    x,y = pixels(w)
    if 3 <= cut and g < 2027:
        stop = np.square((x-640.)/820.)+np.square((y-360.)/570.)
        image = image*(1.-.245*smooth(2027.,2003.,g)*stop)[...,None]
    if 5 <= cut <= 8:
        haze = smooth(2440.,2350.,g)
        if haze:
            hot = np.maximum(image[:,:,1]-142.,0.)
            image += (.069*haze*blur(hot,6.*w/1280.))[...,None]
    # 再開や分割撮影で粒を変えない。V8 の原画には追加処理しない。
    rng = np.random.default_rng(900_000+g)
    seed = rng.standard_normal((h,w),dtype="f")
    grain = (.39+.74*fade(2.,55.,image[:,:,1]))*(seed-blur(seed,.91))
    image += grain[...,None]*(.65 if w < 1280 else 1.)*smooth(2551.,2537.,g)*smooth(1230.,1245.,g)
    final = np.clip(np.rint(image),0.,255.).astype("uint8")
    out = dest/"plates"/path.name
    out.parent.mkdir(parents=True,exist_ok=True)
    tmp = out.with_suffix('.writing.png')
    check(cv.imwrite(str(tmp),final,[cv.IMWRITE_PNG_COMPRESSION,3]),out)
    tmp.replace(out)
    return dict(G=g,cut=cut,F=f,sha256=sha(out),rgb=card['raw'],camera=card['camera'],
                mean=round(float(final[:,:,1].mean()),4),elapsed=card["seconds"])


def run(take, dest, picks, jobs, background=None):
    check(all(re.fullmatch("[a-zA-Z][a-zA-Z0-9_-]+", s) for s in (take,dest)), "テイク")
    # 空の積分では旧版のセンサー設定を一時的に変える。ほかの現像スレッドより先に1回だけ行う。
    air_frame = next((g for g in picks if 2352 <= g < 2478), None)
    if air_frame is not None:
        width = load(OUT/take/f"camera/{air_frame}.json")["stamp"]["width"]
        open_air(1280 if background == BASE else max(width,1280))
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(lambda g: process(OUT/take, OUT/dest, g, background), picks))
    check(len(set(row["sha256"] for row in results))==len(results), "同一原画")
    # 照明・カメラの撮影票とは別に、現像を決めたソースを記録する。
    sources = ["develop.py","clock9.py"]
    if air_frame is not None:
        sources += ["../current/skies.py","../retake_v7/skies/loft.py",
                    "../retake_v7/skies/nightfall.py","../retake_v8/landscape/coast.py"]
    if min(picks)<START[4]:
        sources.append("departure.py")
    if ((min(picks)<START[3] and max(picks)>=START[1]) or
        (min(picks)<START[6] and max(picks)>=START[5])):
        sources += ["weather.py","cloudbanks.cpp","../retake_v7/skies/troposphere.cpp"]
    save(OUT/dest/f"{picks[0]}_{picks[-1]}.json",
         dict(input=take,background=("旧Gの再撮影" if background and background!=BASE else
              "720pの代用背景（試験）" if background else "標準"),recipe={p:sha(HERE/p) for p in sources},count=len(results),frames=results))
    print(dest,len(results),"frames",sum(r["elapsed"] for r in results),flush=True)


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("take")
    p.add_argument("dest")
    p.add_argument("spec")
    p.add_argument("--jobs", type=int, default=4)
    sky = p.add_mutually_exclusive_group()
    sky.add_argument("--background",type=Path,help="出力と同じ解像度の旧G原画のディレクトリ")
    sky.add_argument("--reference-sky",action="store_true",help="撮影試験のみ、720pの背景を代用する")
    args = p.parse_args()
    folder = None
    if args.background:
        folder = args.background.resolve(strict=True)
        check(folder.is_dir() and folder!=BASE.resolve(),"--background は再撮影した旧Gのフォルダ")
    run(args.take,args.dest,frames(args.spec,CUT+1,LAST),args.jobs,BASE if args.reference_sky else folder)
