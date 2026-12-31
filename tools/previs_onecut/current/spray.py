"""噴煙の遮蔽と火の粉の光学。V6の放射輸送と同じ時間、寸法に比例した点像を使う。"""
from contextlib import contextmanager
import math
from pathlib import Path
import shutil

import cv2
import numpy as np

from depth63.lens import rise
from plume27 import ember, shutter, volume
from plume27.volume import arclight, ascent, diffuse, image_grid, scatter, stock
from kit import require


def box(radius, scale):
    """対称なフィルタの中心は同じ画素に置く。"""
    return (2*math.floor(radius*scale+.5)+1,)*2


def trails(a, depth, camera, travel, n):
    # 原寸で視野の端の判定まで行う。原関数が使うのはここでは depth の寸法だけ。
    # 旧画素中心を原点とした端点を、露光直前に新しい画素中心へ移す。
    k = depth.shape[1]/1280
    def standard(lens):
        result = lens.copy()
        result[12:16] /= k
        return result
    track = None if travel is None else tuple(standard(c) for c in travel)
    paths, stats = ember.trails(a,np.broadcast_to(0.,(720,1280)),standard(camera),track,n)
    if paths is not None:
        paths[:,:4] = (paths[:,:4]+.5)*k-.5
        paths[:,6:9] *= k*k
        paths[:,9] *= k
        stats["optical_length"] *= k
    return paths, stats


class Sparks(ember.SparkExposure):
    def add(self, a, depth, camera, fog, travel, n, index):
        paths, stats = trails(a,depth,camera,travel,n)
        if index == n//2:
            self.details = stats
        if paths is None:
            return
        h,w = depth.shape
        margin = math.ceil(5*w/1280)
        xy = paths[:,:4].reshape(-1,2)
        x,y = np.maximum(0,np.floor(xy.min(axis=0)).astype(int)-margin)
        u,v = np.minimum([w,h],np.ceil(xy.max(axis=0)).astype(int)+margin+1)
        paths[:,:4] -= [x,y,x,y]
        region = np.s_[y:v,x:u]
        if self.light is None:
            self.light = np.zeros((h,w,3),'f')
        sample = ember.splat(depth[region],paths,source_visibility=n>1)
        sample *= 1.-.947*np.clip(fog[region],0.,1.)[:,:,None]
        self.light[region] += sample/n

    def finish(self):
        image = self.light
        if image is None:
            return None,self.details
        light = image+.205*diffuse(image,2.71*(image.shape[1]/1280))
        require(light.min() >= 0. and np.isfinite(light).all(), "火の粉の露光")
        return light,dict(self.details,emax=float(light.max()),flux=float(light.sum()))


def water(root, width):
    """元ファイルは保持し、二倍標本の水膜の点像だけをビルド時に決める。"""
    src = volume.HOME/'transport.cpp'
    code = src.read_text()
    k = width/1280
    radius = math.ceil(7*k)
    for key, value in (("static constexpr int width=14;",f"static constexpr int width={2*radius};"),
                       ("(2.f*1.13f)",f"(2.f*1.13f*{k!r}f)")):
        require(code.count(key) == 1, "水膜の輸送コードが更新されたため確認が必要")
        code = code.replace(key,value)
    target = Path(root)/"plume27"
    target.mkdir()
    (target/'transport.cpp').write_text(code)
    header = target.parent/'depth63'
    header.mkdir()
    shutil.copyfile(src.parents[1]/'depth63/contact.hpp',header/'contact.hpp')
    return target


@contextmanager
def optics(root, width):
    original = volume.HOME, volume.integrate, shutter.SparkExposure, ember.SparkExposure
    try:
        if width != 1280:
            volume.HOME = water(root,width)
        volume.integrate = integrate
        shutter.SparkExposure = ember.SparkExposure = Sparks
        yield
    finally:
        volume.HOME, volume.integrate, shutter.SparkExposure, ember.SparkExposure = original


def integrate(rays,a,z,depth_map):
    if a<=75:
        return
    h,w=z.shape
    k=w/1280
    rgba=rays[:,:,:4]
    if a<189:
        scale=rise(min((189.-a)/43.,(a-75.)/16.))
        rgba+=(cv2.GaussianBlur(rgba,(0,0),1.36*w/1280.)-rgba)*scale
    if a<=146:
        return
    # 1画素幅に満たない隙間にも、4本中の最遠と最近の両方を使う。
    far=np.minimum(depth_map.reshape(h,2,w,2).max(axis=(1,3)),350.)
    kernel=np.ones(box(3,k),'u1')
    near=cv2.erode(np.minimum(z,350.),kernel)
    span=cv2.dilate(far,kernel)-near
    coverage=np.clip((span/np.maximum(.1,near)-.008)*66.,0.,1.)
    weight=cv2.GaussianBlur(coverage,box(2,k),.88*k)*rise((a-146.)/43.)
    # 合成時に噴流と蒸気の比率で補正するため、各々の寄与も同じ開口で測る。
    for field in (rgba,rays[:,:,6:8]):
        field+=(cv2.GaussianBlur(field,(0,0),1.36*w/1280.)-field)*weight[:,:,None]


def transmitted(base,trans,span,z,jets,a):
    base=np.maximum(0.,base)
    ambient=base*trans[:,:,None]
    if a<=146:
        return ambient
    # 原板に混じった背景の炎には背景側の透過率を適用する。
    # 前景の色は透過率が高い側の近傍から推定し、差分だけを減衰させる。
    k=z.shape[1]/1280
    kernel=np.ones(box(3,k),'u1')
    low=cv2.erode(trans,kernel)
    high=cv2.dilate(trans,kernel)
    edge=np.clip(span/np.maximum(.1,.05*z),0.,1.)*rise((a-146.)/43.)
    edge=cv2.GaussianBlur(cv2.dilate(edge,np.ones(box(1,k),'u1')),box(2,k),.9*k)
    edge*=np.clip(cv2.dilate(jets,kernel)*8.,0.,1.)
    yy,xx=np.where((edge>0)&(high-low>.01))
    # 平坦な透過領域や蒸気のみの鉄骨には適用しない。
    face=np.where((trans>=high-.08)[:,:,None],base,1.)
    floor=cv2.erode(face,kernel)[yy,xx]
    delta=np.maximum(0.,base[yy,xx]-floor)
    ambient[yy,xx]-=delta*((trans[yy,xx]-low[yy,xx])*edge[yy,xx])[:,None]
    return ambient


def expose(image,volume,z,camera,a,extras=None,travel=None):
    h,w=image.shape[:2]
    # 色は linear-sRGB。発光を加えた部分にだけ、白飛びしない連続肩特性を適用。
    # 散乱エネルギーと透過率は同じ空間窓で積分し、細部の対比を保存する。
    sigma=w/1280.
    fog=volume[:,:,7]
    bound=np.minimum(z,350.)
    protect=cv2.dilate(bound,np.ones(box(1,sigma),'u1'))-cv2.erode(bound,np.ones(box(1,sigma),'u1'))
    weight=(np.minimum(1.,fog*4.)*np.clip(1.-protect/np.maximum(.27,.05*bound),0.,1.))[:,:,None]
    corrected=volume[:,:,:4]
    low=diffuse(corrected,.845*sigma)
    contrast=np.amax(np.abs(low-corrected),axis=2,keepdims=True)
    corrected=corrected+(low-corrected)*(weight*(1./(1.+1534.*contrast**2)))
    # 流れの内部では発光と透過を同時に積分する。金属の輪郭をまたぐ領域は原サンプルを使う。
    moving=ascent.smooth(a,224.,270.)*(1.-ascent.smooth(a,449.,503.))
    if moving:
        mix=moving*np.minimum(1.,volume[:,:,6]*6.9)*np.clip(1.-protect/np.maximum(.186,.018*bound),0.,1.)
        low=diffuse(corrected,.994*sigma)
        corrected+=(low-corrected)*mix[:,:,None]
    trans=corrected[:,:,3]
    jets=volume[:,:,6]
    steam=volume[:,:,7]
    impact=corrected[:,:,:3]
    # 手前と奥を隔てる境界では、熱によって手前の固体を動かさない。
    depth=np.minimum(z,350.)
    dilated=cv2.dilate(depth,np.ones(box(2,sigma),'u1'))
    eroded=cv2.erode(depth,np.ones(box(2,sigma),'u1'))
    guard=np.clip(1.-(dilated-eroded)/np.maximum(.76,.182*depth),0,1)
    shift=volume[:,:,4:6]*guard[:,:,None]*(w/1280.)
    x,y=image_grid(w,h)
    base=stock.LIGHT[image[:,:,::-1]]
    refracted=cv2.remap(base,x+shift[:,:,0],y+shift[:,:,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    # 熱の屈折による錯乱円。レンズ側には少量の広角の散乱と近い柔らかな芯を残す。
    heat=np.linalg.norm(shift,axis=2)
    refracted+=(diffuse(refracted,.816*sigma)-refracted)*np.minimum(.41,.319*heat/sigma)[:,:,None]
    gate=np.clip(jets,0.,2.)
    sigma=w/1280
    # 光源付近の分光散乱と、前玉・絞りの間の離れた弱いベール。
    light=diffuse(gate,max(.82,4.9*sigma))*.138+scatter(gate,21.3*sigma)*.248+scatter(gate,72.*sigma)*.319
    flight=ascent.smooth(a,225.,314.)*(1.-ascent.smooth(a,423.,499.))
    light*=1.-flight*.426
    veiling=light[:,:,None]*np.array([1.,.439,.162],'f')
    extra=impact+veiling
    if extras is not None:extra+=extras
    sparks,details=arclight(a,z,camera,volume,travel)
    if sparks is not None:extra+=sparks
    ambient=transmitted(refracted,trans,protect,bound,jets,a)
    # 既に白い部分では再度トーンカーブを通さない。増分だけを残りの表示域に写す。
    knee=np.maximum(.027,1.-ambient)
    # 下流が画面を占める時間帯は肩を長くし、複数の噴流が重なる白熱部にも濃淡を残す。
    energy=extra/knee
    if flight:
        duration=.483*flight
        energy=np.log1p(energy*duration)/duration
    linear=ambient+knee*(-np.expm1(-energy))
    output=np.rint(255.*stock.kit.display(np.clip(linear,0.,1.),stock.kit.VIEW)).clip(0,255).astype('u1')[:,:,::-1]
    stats=dict(embers=details,peak_jet=float(jets.max()),rays=int((jets>.1).sum()),opaque=int((steam>.56).sum()),
             opacity=float(steam.mean()),peak_refraction=float(heat.max()),rms_refraction=float(np.mean(heat*heat)**.5),
             clipped=int((output.min(axis=2)==255).sum()),positive=int((output.min(axis=2)>235).sum()))
    return np.ascontiguousarray(output),stats
