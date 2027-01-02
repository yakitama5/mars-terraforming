"""大西洋の月と雲。カメラの姿勢と撮影レンズから全画素の視線を求める。"""
from functools import cache
import math

import cv2 as cv
import numpy as np

from clock9 import INPUT, OUT, smooth
from develop import blur, fade, mat, mix, pixels, read
from register import project
from optics.path import EARTH
import weather
from sea.latitude import REFERENCE


@cache
def lunar_surface():
    return cv.imread(str(INPUT/"lroc_color_2k.jpg"), cv.IMREAD_GRAYSCALE)


def projection(camera, width):
    # 水平な単位座標。画面をロールさせても雲の底と月の模様は水平線に従う。
    z = mat([0.,0.,1.])
    axis = mat(camera["moon"])
    right = np.cross(axis,z)
    right /= np.linalg.norm(right)
    ahead = np.cross(z,right)
    up = np.cross(right,axis)
    m = np.stack([right,ahead,z],axis=1)
    view = weather.directions(camera["view"],width).reshape(4,3)
    local = np.ascontiguousarray(view@m)
    local[0] += mat([camera["ship_x"],0.,0.])@m
    return local,axis@m,up@m


def clouds(g,info,width,deck=False):
    n = min(width, 768)
    instant = 16. + (g-1290)/30.
    ray,_,_ = projection(info,n)
    high = ray.copy()
    high[0] += [2378.,2805.,0.] if deck else [1332.,2114.,0.]
    # 積雲と水平線の低い雲の速度差。V9原撮と同じ3D密度分布で視線と光を積分。
    high[:,:2] = high[:,[1,0]] * mat([1.,-1.])
    h = n*9//16
    aloft = np.zeros((h,n,4),"f")
    low = np.zeros((h,n,2),"f")
    weather.library().strata(n,h,high,instant,3,aloft)
    if deck:
        ray[0]+=[-2238.,169.,0.]
    weather.library().banks(n,h,ray,instant,3,low)
    def unpack(x):
        return cv.split(cv.resize(x,(width,width*9//16),interpolation=cv.INTER_CUBIC))
    if not deck:
        return unpack(aloft),unpack(low)
    # カメラが舷側へ回ると、月の下の積雲を横から見る。右舷方向の
    # 水平線の上には、同じ風に乗るさらに遠い雲列を残す。
    horizon=np.zeros_like(low)
    side=ray[:,[1,0,2]].copy()
    side[:,0]*=-1.
    side[0]+=[-1130.,1913.,-135.]
    side[1:,2]*=2.538
    if side[1,1]+max(.0,(n-1)*side[2,1])+max(.0,(h-1)*side[3,1])>0.:
        weather.library().banks(n,h,side,instant,2,horizon)
    return unpack(aloft),unpack(low),unpack(horizon)


@cache
def star_map():
    # 観測星の周りにも同じ天球の恒星を置く。船が揺れても局所の甲板を軸にしない。
    rng = np.random.default_rng(1693)
    angle = rng.random(4420)*math.tau
    z = rng.random(len(angle))
    r = np.sqrt(1.-z*z)
    stars = np.stack((r*np.cos(angle),r*np.sin(angle),z),axis=1)
    stars[0] = REFERENCE
    flux = np.exp(-rng.random(len(angle))*4.11)*261.
    # 観測星は球面上でサブピクセルの明部とその周りの散乱光を別に積分する。
    flux[0] = .0
    return stars,flux


def points(info,width,bright=False):
    h = width*9//16
    view = info["view"]
    rotation = np.asarray(view["rotation"]).reshape((3,3))
    star,flux = star_map()
    x,y,z = (star@rotation).T
    f = view["focal"]*width/1280.
    x = width*view["center"][0]-.5-f*x/z
    y = h*view["center"][1]-.5+f*y/z
    valid = (z<-.12)&(x>0)&(y>0)&(x<width-1)&(y<h-1)
    x,y = x[valid],y[valid]
    u,v = np.floor(x).astype('i'),np.floor(y).astype('i')
    if bright:
        # 同じ星図から、船の上で向きを変えるときに柱の脇を通る明るい星だけを開く。
        # 観測対象の星は先の雲間。横顔のカメラはそこから既に直角以上離れている。
        flux=flux.copy()
        flux[[4182,2556,352,1538,4084,349,2957,3389,3553]]=(1830.,2430.,1320.,1170.,870.,722.,647.,897.,5140.)
        flux[flux<270.]*=.85
    amount = flux[valid]*(width/1280.)**1.37
    rough = np.zeros((h,width),"f")
    for j in (0,1):
        for k in (0,1):
            np.add.at(rough,(v+j,u+k),amount*(1.-abs(x-u-k))*(1.-abs(y-v-j)))
    if bright:
        return blur(rough,1.12*width/1280.)+.49*blur(rough,3.8*width/1280.)
    return blur(rough,.67*width/1280.)


def channel(g,info,width,dx,dy,dz):
    """西風が層雲に開けた細い隙間。天球上の視線は船上の二孔と同じ。"""
    if not 1295<=g<=1450:
        return 1.,0.
    star=star_map()[0][0]
    moon=mat(info['moon'])
    ahead=moon[:2]/np.linalg.norm(moon[:2])
    a=star[0]*ahead[1]-star[1]*ahead[0]
    b=star[:2]@ahead
    z=star[2]
    horizontal=math.hypot(a,b)
    u=(b*dx-a*dy)/horizontal
    v=horizontal*dz-(a*dx+b*dy)*z/horizontal
    towards=a*dx+b*dy+z*dz
    # 雲間は天球に対して横へ流れ、星の光は帆・桁・索の露光よりも奥に留まる。
    along=u-.00114*(g-1365.)
    mark=v+.008*np.sin(43.*along+.24)+.004*np.sin(88.*along+.017*(g-1331))
    opening=np.exp(-np.square(along/.067)-np.square(mark/.039))*(towards>.95)
    sigma=math.hypot(.422,.916*width/1280.)/(info['view']['focal']*width/1280.)
    r=(u*u+v*v)/(sigma*sigma)
    light=(267.*np.exp(-.591*r)+83.*np.exp(-.062*r)+31.*np.exp(-.0069*r))*(towards>.95)
    return 1.-.891*opening,light


def sky(g,info,width):
    (cover,sun,cirrus,altitude),(banks,scatter),(bank,lit) = clouds(g,info,width,deck=True)
    ray,axis,up = projection(info,width)
    y,x = np.ogrid[:width*9//16,:width]
    x,y = x.astype("f"),y.astype("f")
    dx,dy,dz = [o+x*u+y*v for o,u,v in ray[1:].T]
    norm = np.sqrt(dx**2+dy**2+dz**2)
    dx,dy,dz = dx/norm,dy/norm,dz/norm
    density,guide=channel(g,info,width,dx,dy,dz)
    cos = np.clip(dy*axis[1]+dz*axis[2],-1.,1.)
    dist = np.arccos(cos)
    # 星野と層雲の奥に月。LROCの地図をR1と同じ経緯・傾きで球へ貼る。
    radius = .061
    r = dist/radius
    haze = np.exp(-np.maximum(0.,dz)*4.1)
    rim = np.exp(-dist**2*5.)
    fog = np.exp(-r*.52)
    image = mat([32.,17.,8.]) + haze[...,None]*mat([65.,55.,43.])
    starlight=points(info,width)
    # 甲板へ渡る前に層雲の下へ降り、淡い星まで見える露出にする。
    open_sky=smooth(1392.,1423.,g)
    if open_sky:
        starlight+=open_sky*(points(info,width,True)-starlight)
    image += ((starlight+guide)*fade(.029,.215,dz))[...,None]*mat([1.,.969,.933])
    image += (rim*.63+fog+.303*cirrus)[...,None]*mat([72.,65.,57.])
    tau = .794*np.clip(cover,.0,1.)*fade(.008,.133,dz)*density
    # 高層と低層では光の回り込みが異なる。遠い層の硬い銀縁に広がりを持たせる。
    sun=.682*sun+.318*blur(sun,7.1*width/1280.)
    scatter=.766*scatter+.234*blur(scatter,5.2*width/1280.)
    high = mat([33.,22.,14.]) + (sun*(.793+.594*rim)+altitude*.25)[...,None]*mat([112.,101.,88.])
    image = mix(image,high,(tau*.86)[...,None])
    distant = (fade(.357,.706,dx)*fade(.78,.41,dy)*fade(.037,.104,dz)
               *fade(.312,.168,dz)*np.clip(bank,0.,1.)*.741)
    far=mat([45.,33.,23.])+lit[...,None]*mat([78.,66.,55.])
    image=mix(image,far,distant[...,None])
    guard = np.clip(banks,.0,1.)*fade(.335,.56,dy)*density
    edge = 3.65*guard*(1.-guard)
    cloud = (mat([35.,25.,17.]) + (scatter*(1.164+.849*rim)+.104*cirrus)[...,None]*mat([107.,98.,86.]))
    image = mix(image,cloud,guard[...,None])
    image += ((edge*.688+.302*guard)*rim)[...,None]*mat([48.,46.,41.])
    # 薄い雲を通して月光が散り、明部は輪郭の外へ漏れる。
    halo = np.exp(-np.square(r*.29))*.47+np.exp(-np.square(r*.72))*.42
    through = (1.-.81*guard)*np.exp(-.52*tau-.31*cirrus)
    image += (halo*(.36+.64*through))[...,None]*mat([112.,107.,94.])
    # 月の周りは同じ5層を旧撮影と同じ方向から見る。下層の雲堤へは空間的につなぐ。
    if np.min(r)<7.9 and g<1450:
        from sea.tradewind import scatter as earlier
        coast,cover=earlier(g,info,axis,up,width,projection,radius)
        nearby=fade(7.9,2.83,r)*fade(.049,.202,dz)*smooth(1450.,1412.,g)
        coast+=(.156*halo)[...,None]*mat([112.,107.,94.])
        coast+=((starlight+guide)*fade(.029,.215,dz))[...,None]*mat([1.,.969,.933])
        image=mix(image,coast,nearby[...,None])
    else:
        nearby=.0
        cover=.0
    if np.min(r)<1.05:
        # 直線を保つ広角レンズの周辺では光軸と月を含む方向に余分な倍率が乗る。
        # 天球上の月面接平面でこの成分だけを戻す。月心と雲、散乱光の角距離は維持。
        cx,cy = info["view"]["center"]
        principal = ray[1]+ray[2]*(width*cx-.5)+ray[3]*(width*9//16*cy-.5)
        principal /= np.linalg.norm(principal)
        along = np.clip(principal@axis,.48,1.)
        u,v = principal[0],principal@up
        vertical = dy*up[1]+dz*up[2]
        correction = (u*dx+v*vertical)*(.97/(along*(1.+along)))
        east = (dx+u*correction)/math.sin(radius)
        north = (vertical+v*correction)/math.sin(radius)
        disc = np.hypot(east,north)
        source = project(lunar_surface(),(east,north),EARTH)
        silver = np.clip((source.astype("f")-153.)*1.741+135.,41.,251.)
        core = blur(silver,.53*width/1280.)[...,None]*mat([1.085,1.006,.947])
        # 透けた薄い雲の濃淡を月面にも連続させ、散乱光を遮蔽の手前へ残す。
        occ = np.exp(-.209*tau-.079*cirrus-.116*guard)
        occ=mix(occ,1.-.216*cover,nearby)
        mask = occ*fade(1.043,.959,disc)*(cos>0.)
        mask = blur(mask,1.132*width/1280.)
        image = mix(image,core,mask[...,None])
    fog = mat([81.,63.,47.]) + np.exp(-np.square(dx/.29))[...,None]*mat([38.,35.,31.])
    image = mix(image,fog,(fade(.146,-.041,dz)*.83)[...,None])
    # 海霧は水平線に近いほど光路長が伸びる。月の側で少しだけ霧に光が回る。
    gleam = np.exp(-np.square(dx/.291))*fade(.74,.99,dy)
    distance = np.maximum(dz+.0038,.0)
    low = np.exp(-np.power(distance/.0245,1.28))
    scatter = mat([73.,53.,34.]) + gleam[...,None]*mat([7.7,6.6,5.8])
    image = mix(image,scatter,(low*.963)[...,None])
    optical = info['exposure']
    f = optical['focal']
    coc = f*f*width/(optical["sensor"]*optical["stop"]*max(40.,1000.*optical["focus"]-f))
    spread = math.hypot(.72*width/1280.,coc*.258*smooth(1374.,1438.,g))
    return blur(image,min(6.,spread))


def develop(g,rgba,info):
    h,w = rgba.shape[:2]
    result = rgba[:,:,:3].astype("f")
    mask = rgba[:,:,3:]/255.
    if g<1311:
        # 帆を囲む海・舷側で失う環境光を、R1の入りの黒と中間調へ合わせる。
        # G1291〜1294の同じカメラで実測。帆の外を初めて見る前に補正を終える。
        grey = result[:,:,1:2]
        lifted = (1.-.71*fade(28.,151.,grey))*fade(0.,24.,grey)
        result += smooth(1311.,1295.,g)*lifted*mat([6.17,5.34,4.83])
    if 1295<g<1443 or 1446<g<1533:
        from sea.deck_light import expose
        expose(g,info,result)
    if np.min(mask)<1.:
        # 遮蔽物の細い縁。白飛びした星芯を面積比以上に通さない。
        behind = sky(g,info,w)
        limit = smooth(1362.,1376.,g)*smooth(1418.,1403.,g)
        behind -= limit*np.maximum(0.,behind-255.)
        result = mix(behind,result,mask)
    if 1334<g<1409:
        from sea.froth import scatter
        result=scatter(g,info,result)
    return result


if __name__=='__main__':
    import argparse
    from clock9 import check, frames, load, sha
    cli = argparse.ArgumentParser()
    cli.add_argument("take")
    cli.add_argument("spec")
    cli.add_argument("--print",default="developed")
    args = cli.parse_args()
    base = OUT/"Pattern13"/"Sea"
    folder = base/args.take
    dest = folder/args.print
    check(dest.resolve().is_relative_to(base),"現像先")
    dest.mkdir(parents=True,exist_ok=True)
    for g in frames(args.spec,1288,1710):
        receipt = load(folder/f"camera/{g}.json")
        path = folder/f"raw/{g}.png"
        check(sha(path)==receipt["raw"], path.name)
        frame = develop(g,read(path).astype("f"),receipt["camera"])
        check(cv.imwrite(str(dest/path.name),np.uint8(np.clip(np.rint(frame),0.,255.))),path.name)
