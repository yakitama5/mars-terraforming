"""月の出から窓への引き。海の光源と同じ天球座標に合わせてカメラを引く。"""
import math
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

MASTER = Path(__file__).resolve().parents[1] / 'master'
if str(MASTER) not in sys.path:
    sys.path.insert(0, str(MASTER))
import clouds
import valley
from timeline import BASE, OUT, OLD, prior, read
from skyplate import smoothstep, sightline
from stock import LIGHT

ROOT = OUT / 'moon24d'
PLATES = OUT / 'C/01/plates'
W, H = 1280, 720
STILL = BASE / 'assets/v4_retake_assets/scene03/final01_tests/clear_moon/0124.png'


def ease(a,b,x):
    t = min(1.,max(0.,(x-a)/(b-a)))
    return t*t*t*(10+t*(-15+t*6))


@lru_cache(None)
def data(s,f):
    return read((BASE / prior()[OLD[s-1]+f-1]['input']).with_suffix('.json'))


@lru_cache(None)
def source(s,f):
    info = data(s,f)
    cam = np.array(info['camera']['camera_world'])
    axis, ratio, unit, _ = sightline(s,f)
    focal = W * unit
    elevation = math.asin((cam[:3,:3] @ axis)[2])
    pitch = math.asin(-cam[2,2])
    x = W/2 - focal*axis[0]/axis[2]
    y = H/2 + focal*axis[1]/axis[2]
    r = focal*ratio/math.sqrt(1.-ratio*ratio)
    return cam, focal, elevation, pitch, x, y, r


@lru_cache(None)
def camera(f):
    # 海に出た瞬間から原板と水平線を共有。月に対する傾きは、水平線が
    # 写らない時間に補正する。ズームの頂点・窓への速度・海の時間は維持する。
    _, focal, _, old_pitch, x, y, r = source(3,f)
    _, ref, el, _, _, _, rad = source(3,275)
    tangent = rad/ref
    old_horizon = H/2 + focal*math.tan(old_pitch)
    target_y = 340.6 - 114.6*ease(125,254,f)
    target_y += ease(231,269,f)*(y-target_y)
    y += ease(122,125,f)*(target_y-y)
    # 水平線が見える時刻の焦点距離を、2本の光線の挟角から逆算。
    d, q = old_horizon-H/2, H/2-y
    k = (d+q)/math.tan(el)
    aligned = (k+math.sqrt(k*k+4*d*q))*.5
    t = (f-124)/68.
    # 接写のピークでは速度ゼロ。海が入る前にレンズの速度まで合わせる。
    # F192 で水平線が規定する半径・速度・加速度に接続する単一の五次曲線。
    curved = 245.8 + t*t*(-190+t*(181.582+t*(-89.441+t*15.878)))
    new_r = r + ease(122,125,f)*(curved-r)
    new_focal = new_r/tangent
    if f>=192: new_focal = aligned
    new_r = new_focal*tangent
    pitch = el + math.atan((y-H/2)/new_focal)
    # 同じ方向ベクトルへの投影。カメラの小さな水平振りも含める。
    pos = data(3,275)['sky']['center'] - source(3,275)[0][:3,3]
    az = math.atan2(pos[0],pos[1])
    az -= math.atan((x-W/2)/new_focal/math.cos(el))
    sa, ca = math.sin(az), math.cos(az)
    sp, cp = math.sin(pitch), math.cos(pitch)
    rotation = np.array([[ca,-sa*sp,-sa*cp],[-sa,-ca*sp,-ca*cp],[0.,cp,-sp]])
    axis = rotation.T @ (pos/np.linalg.norm(pos))
    y = H/2 + new_focal*axis[1]/axis[2]
    x = W/2 - new_focal*axis[0]/axis[2]
    return rotation, new_focal, pitch, x, y, new_r, old_horizon


def trace(f,w=640,h=360):
    # 原板の各セルを基準風速と奥行き別の移流で再積分。地平線の位置と星座を雲に引きずらせない。
    rotation, focal, *_ = camera(f)
    focal *= w/W
    eye = source(3,f)[0][:3,3]
    rays = rotation @ np.array([[(.5-w*.5)/focal,1/focal,0],[(h*.5-.5)/focal,0,-1/focal],[-1,0,0]])
    layers = []
    def pitch_rays(angle):
        c,b=math.cos(angle),math.sin(angle)
        return rotation @ np.array([[1,0,0],[0,c,-b],[0,b,c]]) @ rotation.T @ rays
    for j,(matrix,(ind,depth,sy,power)) in enumerate(zip(data(3,f)['sky']['matrices'], clouds.BANKS, strict=True)):
        inv = np.linalg.inv(matrix)
        def march(view,offset=0.,bank=None):
            origin = inv[:3,:3]@eye+inv[:3,3]
            origin[0] += offset
            dirs = inv[:3,:3]@view
            ray = np.r_[origin,dirs.T.ravel(),-17.+depth*.003,1./(.044*depth),power/sy,
                        view.T.ravel(),eye[2]].astype('f')
            layer = np.zeros((h,w,4),'f')
            clouds.tracer()(w,h,clouds.grid(ind,j in (1,2)) if bank is None else bank,ray,layer)
            return layer
        if j in (0,1):
            # 谷の雲は下縁を通過し、海上の群れは引きの左縁から現れる。
            outgoing = math.radians(5.22+8.*ease(105,166,f))
            shift = (.0133 if j==1 else .0142)*max(0.,265-f)**2+125*(1.-ease(87,152,f))
            layer = march(rays,shift)
            if f<164:
                layer += march(pitch_rays(outgoing),72*ease(108,158,f),valley_grid() if j==1 else None)
        elif j==3:
            layer=march(pitch_rays(math.radians(5.22*(1.-ease(108,159,f)))))
        else:
            layer=march(pitch_rays(math.radians(5.22*(1.-ease(109,196,f)))))
        layers.append(layer)
    return layers


@lru_cache(None)
def disk():
    bgr = cv2.imread(str(STILL))
    _,_,_,_,cx,cy,r = source(3,124)
    v,u = np.indices((H,W),dtype='f')
    valid = ((u+.5-cx)**2+(v+.5-cy)**2 < (r-1.6)**2).astype('f')
    tex = LIGHT[bgr] * valid[:,:,None]
    # 縁の黒い背景の混入を防ぎ、球の接線を出力画素で再計算。
    for sigma in (1.1,2.1,3.1):
        raw = cv2.GaussianBlur(tex,(0,0),sigma)
        cover = cv2.GaussianBlur(valid,(0,0),sigma)
        select = (valid<.5)&(cover>.008)
        tex[select] = raw[select] / cover[select,None]
        valid[select] = 1.
    return tex


def plate(g):
    return cv2.imread(str(PLATES / f'{g:04}.png'))


@lru_cache(None)
def dither():
    rng = np.random.default_rng(414)
    noise = rng.uniform(-.56,.56,size=(H,W)).astype("f")
    return noise-blur(noise,1.35)


def encode(lin,weight=None):
    rgb = 255*np.where(lin>.0031308,1.055*np.maximum(0,lin)**(1/2.4)-.055,12.92*lin)
    if weight is not None:
        rgb += (weight*dither())[:,:,None]
    return np.rint(rgb.clip(0,255)).astype("u1")


def blur(a,sigma):
    return cv2.GaussianBlur(a,(0,0),sigma)


@lru_cache(None)
def stars():
    # 晴れ間から写った点光源を、窓に達する直前の天空方向へ戻す。
    f = 275
    bgr = plate(1084+f)
    y = bgr[:,:,1].astype('f')
    local = y - cv2.medianBlur(y,5)
    v,u = np.where((local>4)&(local>=cv2.dilate(local,np.ones((3,3),'u1')))&(y<149))
    cam, focal, _, _, cx,cy,r = source(3,f)
    valid = (v<375)&((u-cx)**2+(v-cy)**2>(r+5)**2)
    v,u = v[valid],u[valid]
    rays = cam[:3,:3] @ np.stack([(u+.5-W/2)/focal,(H/2-v-.5)/focal,-np.ones_like(u)])
    return rays, local[v,u]


def backdrop(f,alt):
    t = np.array([.0,.021,.048,.076,.104,.131,.158,.185,.212,.238,.31])
    tones = LIGHT[np.array([[28,60,87],[22,52,77],[12,38,61],[9,35,56],[8,31,52],[6,27,46],
              [3,22,41],[2,19,37],[1,17,34],[1,16,33],[0,15,30]])[:,::-1]]
    back = np.stack([np.interp(alt,t,c) for c in tones.T],axis=2).astype('f')
    rays,lum = stars()
    rot, focal, *_ = camera(f)
    axes = rot.T @ rays
    u = W/2 - focal*axes[0]/axes[2]-.5
    v = H/2 + focal*axes[1]/axes[2]-.5
    gain = np.zeros((H,W),'f')
    for i,j in [(0,0),(0,1),(1,0),(1,1)]:
        x = np.floor(u).astype(int)+i
        y = np.floor(v).astype(int)+j
        sel = (x>=0)&(x<W)&(y>=0)&(y<H)
        intensity = (1-abs(x-u))*(1-abs(y-v))*(lum/255.)**1.6
        gain[y[sel],x[sel]] += intensity[sel]
    return back + (blur(gain,.71)*4.2)[:,:,None]*np.array([1.3,1.,.8],'f')


def draw(f):
    rotation, focal, _, cx,cy,r,_ = camera(f)
    cx,cy,r = map(float,(cx,cy,r))
    s = r/133.
    v,u = np.ogrid[:H,:W]
    x = (u.astype('f')+.5-W/2)/focal
    y = (H/2-v.astype('f')-.5)/focal
    alt = (rotation[2,1]*y-rotation[2,2])/np.sqrt(1+x*x+y*y)
    # 丘の残照と海の水平線の間で、月の低空の青をゆっくり戻す。
    back = backdrop(f,alt + .084*(1.-ease(97,184,f)))
    _,_,_,_,px,py,pr = source(3,124)
    # 同じ面の同じ月面地形。月の回転・自転は加えない。
    value = disk()
    # 水平移動や引きで小さくなる地形は連続した画素幅で積分する。
    sigma = .45*math.sqrt(max(0.,(pr/r)**2-1.))
    if sigma>.17:
        value = blur(value,sigma)
    x = (u.astype('f')+.5-cx)*pr/r+px-.5
    y = (v.astype('f')+.5-cy)*pr/r+py-.5
    tex = cv2.remap(value,np.broadcast_to(x,(H,W)).astype("f"),np.broadcast_to(y,(H,W)).astype("f"),cv2.INTER_CUBIC)
    dist = r-np.hypot(u.astype('f')+.5-cx,v.astype('f')+.5-cy)
    alpha = smoothstep(-1.2,1.2,dist)
    tex *= (1.01-.12*np.exp(-np.square(dist/(4*s))))[:,:,None]
    scene = back+(tex-back)*alpha[:,:,None]
    silver = np.array([1.156,.836,.647],'f')
    layers = trace(f)
    tau = np.zeros((360,640),'f')
    light = tau.copy()
    for layer,k in zip(layers,(.22,.29,.167,.217,.263),strict=True):
        light += np.exp(-tau)*layer[:,:,1]*k
        tau += layer[:,:,0]
    coverage = cv2.resize(1.-np.exp(-tau),(W,H))
    coverage = blur(coverage,.93*s)
    radiance = blur(cv2.resize(light,(W,H)),1.03*s)
    glow = blur(alpha,10*s)*.012+blur(alpha,2.5*s)*.009
    # 厚い奥は夜の影。薄い雲が月を通る部分だけ散乱を増やす。
    radiance += .36*(radiance-blur(radiance,5.9*s))
    scatter = np.maximum(0,radiance) + coverage*(.007+.072*blur(alpha,20*s)) + glow
    scene = scene*(1.-coverage*(.86+.03*alpha))[:,:,None]+scatter[:,:,None]*silver
    phase = np.minimum(1.,coverage*2.7)*np.exp(-np.square(dist/(13*s)))
    scene += (blur(scene,3.75*s)-scene)*phase[:,:,None]*.81
    return scene,dist,coverage,alt


def apply(bgr,s,f):
    """C/01 の720p現像済み原板を受け取る。指定外では入力と同じ配列を返す。"""
    if s!=3 or f<=31 or f>=278:
        return bgr
    assert bgr.shape==(H,W,3) and bgr.dtype==np.uint8
    if f<=111:
        bgr=early(bgr,f)
        if f<=96:return bgr
    sky,dist,_,alt = draw(f)
    blend = ease(96,111,f)*(1.-ease(260,278,f))
    # 海の水面には触れない。水平線手前は原板の大気の色へつなぐ。
    weight = blend*smoothstep(.002,.024,alt+.085*(1.-ease(115,160,f)))
    if f<122:
        # 夕景の縁が画外に出るまでは原板側に残し、ズーム中の月面は露光を保つ。
        disc = smoothstep(-13.,8.,dist)
        weight *= 1.-disc*(1.-ease(106,122,f))
    before = LIGHT[bgr]
    # 原画と同程度の量子化ディザ。海や変更外の画素はビット単位で同一。
    return encode(before+(sky-before)*weight[:,:,None],weight)

@lru_cache(None)
def valley_grid():
    x=np.arange(-512,512,dtype='f')
    t=smoothstep(-62,34,x)*(1-smoothstep(294,378,x))
    old=clouds.grid(1,True)
    return old+(valley.grid()-old)*t[None,:,None,None]


def twilight(f,alt):
    """時間と仰角だけで決まる夕空。RGB原板や雲の透過率には依存しない。"""
    # 夜空と残照の高度減衰・時刻は retake_v4/scene03/night03.py と共通。
    # 明度は現像済みの原板に合わせた近似。広い青い散乱と低空の赤い光を分ける。
    def falloff(low,high):
        u=np.clip((high-alt)/(high-low),0.,1.)
        return np.clip(u*u*u*(10.+u*(6.*u-15.)),0.,1.)
    haze=falloff(-.019,.259)
    glow=(1.-ease(33,99,f))*falloff(.016,.214)**2.8
    day=(1.-ease(32,74,f))**.86
    blue=32.5+31.*haze + day*(47.+77.*haze+16.*(1.-smoothstep(.27,.57,haze)))
    green=15.5+28.*haze + day*(29.+80.*haze+11.*(1.-smoothstep(.32,.74,haze)))
    red=1.4+16.*haze*haze + day*(2.+85.*np.sqrt(haze))
    # 暮色には上限を置く。雲が素通しになっても光量は単調に変化する。
    blue+=(201.-blue)*glow/(.47+glow)
    green+=(242.-green)*glow/(.40+glow)
    red+=(253.-red)*glow/(.061+glow)
    color=np.stack([blue,green,red],axis=2)/255.
    assert np.isfinite(color).all()
    return np.where(color<.04045,color/12.92,((color+.055)/1.055)**2.4)


def early(bgr,f):
    cam, focal, *_=source(3,f)
    rot=cam[:3,:3]
    eye=cam[:3,3]
    w,h=640,360
    rays=rot@np.array([[(1-W/2)/focal,2/focal,0],[(H/2-1)/focal,0,-2/focal],[-1,0,0]])
    inv=np.linalg.inv(data(3,f)['sky']['matrices'][1])
    origin=inv[:3,:3]@eye+inv[:3,3]
    directions=inv[:3,:3]@rays
    ray=np.r_[origin,directions.T.ravel(),-17.+2100*.003,1./(.044*2100),3.22/3.06,
                  rays.T.ravel(),eye[2]].astype('f')
    def march(grid):
        layer=np.zeros((h,w,4),'f')
        clouds.tracer()(w,h,grid,ray,layer)
        return layer
    new=march(valley_grid())
    old=march(clouds.grid(1,True))
    v,u=np.ogrid[:h,:w]
    dx=directions[:,0,None,None]+directions[:,1,None,None]*u+directions[:,2,None,None]*v
    plane=(origin[0]-origin[1]*dx[0]/dx[1]).astype('f')
    cut=smoothstep(-35,56,plane)*(1.-smoothstep(288,359,plane))
    cover=smoothstep(.0002,.025,np.maximum(old[:,:,0],new[:,:,0]))
    mask=cut*cv2.dilate(cover,np.ones((5,5),'u1'))
    if not mask.any():return bgr
    def up(a,sig):
        return blur(cv2.resize(a,(W,H)),sig)
    weight=up(mask,2.55)
    v,u=np.ogrid[:H,:W]
    x=(u.astype('f')+.5-W/2)/float(focal)
    y=(H/2-v.astype('f')-.5)/float(focal)
    alt=((rot[2,0]*x+rot[2,1]*y-rot[2,2])/np.sqrt(1+x*x+y*y)).astype('f')
    sky=twilight(f,alt)
    # 元の色推定や星の列からは独立。海の星は接写側の draw() が投影する。
    s=max(.72,source(3,f)[6]/133)
    opacity=up(1.-np.exp(-new[:,:,0]),.93*s)
    lamp=up(new[:,:,1],1.03*s)
    lamp+=.36*(lamp-blur(lamp,5.9*s))
    t=ease(32,62,f)
    tint=np.array([.44+.716*t,.72+.116*t,1.-.353*t],'f')
    lum=np.maximum(0,lamp)*(.29+.16*(1-t))+.007*opacity
    result=sky*(1.-.86*opacity[:,:,None])+lum[:,:,None]*tint
    before=LIGHT[bgr]
    return encode(before+(result-before)*weight[:,:,None],weight)
