"""手前の鋼板から溝と白熱部までの放射輸送。露光済み原板には増分だけを足す。"""
from pathlib import Path
import ctypes as ct,sys,json,time,subprocess
from functools import lru_cache
import numpy as np,cv2
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME.parent/'master'))
from timeline import *
import stock
from plume27.ember import arclight
from depth26.solids import depth
from steam50.column import material
from depth63.lens import integrate, transmitted
from waterline49.waterfront import layers
from ignition26.countdown import SHIFT,thrust,IGNITION
RESULT=OUT/'plume27'
cv2.setNumThreads(1)

@lru_cache(None)
def engine():
    src=HOME/'transport.cpp'
    RESULT.mkdir(exist_ok=True)
    lib=RESULT/f'steam{sha(src)[:18]}{sha(SRC/"depth63/contact.hpp")[:12]}.dylib'
    if not lib.exists():subprocess.run(['clang++','-Wall','-Wextra','-std=c++17','-O3','-dynamiclib',str(src),'-o',str(lib)],check=True)
    run=ct.CDLL(str(lib)).project_volume
    a=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS')
    b=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
    run.argtypes=[b,a,ct.c_int,ct.c_int]+[ct.c_float]*6+[ct.c_int,a,a,ct.c_float,a,a,ct.c_int,ct.c_int]
    run.restype=ct.c_int
    return run

def coordinates(row,w,h):
    cam=row['camera']
    assert max(map(abs,cam['shift']))<1.e-8
    frame=np.asarray(row['vfx']['placement_check']['origin'])
    m=np.linalg.solve(frame,np.array(cam['camera_world']))
    rot=m[:3,:3]*[1.,-1.,-1.]
    assert np.max(np.abs(rot@rot.T-np.eye(3)))<2.e-5
    fx=cam['projection'][0][0]*w/2
    fy=cam['projection'][1][1]*h/2
    return np.r_[m[:3,3],rot.T.ravel(),fx,fy,w/2,h/2].astype(np.float64)

def shade(row,w,h,a,more=None,threads=4,hazard=1.):
    physical=a+SHIFT
    lift=ascent.height(physical)
    assert abs(row['sim'][0]-lift)<.0001
    camera=coordinates(row,w,h)
    raw,gain=material(row)
    samples=2 if a>=137.5 else 1
    occlusion=row
    offset=row.get('exposure_offset')
    if offset and 320<row['frame']<420:
        jaw=dict(row['vfx'].get('passage',{}))
        jaw.pop('piston_local_z',None)
        occlusion=dict(row,frame=row['frame']+offset,vfx=dict(row['vfx'],passage=jaw))
    depth_map=depth(occlusion,w*samples,h*samples,more)
    z=depth_map if samples==1 else depth_map.reshape(h,2,w,2).min(axis=(1,3))
    if 'screening' in row and 219<=row['frame']<=503:
        # 水の投影点ごとの距離と被覆率を対で保持。点像内での合算は輸送側で行う。
        water,front=layers(row,2*w,2*h,offset=offset)
        assert np.all(np.isfinite(water)) and water.min()>=0 and water.max()<=1
    else:
        water=front=np.empty(0,'f')
    assert z.shape==(h,w) and not np.any(np.isnan(z))
    rays=np.empty((h,w,8),'f')
    early=.394*ascent.smooth(a,IGNITION,IGNITION+11)+.606*thrust(a)
    ier=engine()(camera,depth_map,w,h,a,lift,early,.776*hazard,1.0,.874,threads,rays,
                 raw,gain,water,front,samples,2 if water.size else 0)
    assert ier==0 and np.isfinite(rays).all()
    assert rays[:,:,3].min()>=0. and rays[:,:,3].max()<=1.
    integrate(rays,a,z,depth_map)
    return rays,camera,z

@lru_cache(None)
def image_grid(w,h):
    return np.meshgrid(np.arange(w,dtype='f'),np.arange(h,dtype='f'))

def diffuse(field,radius):
    return cv2.GaussianBlur(field,(0,0),radius)

def scatter(field,radius):
    h,w=field.shape[:2]
    small=cv2.resize(field,(w//4,h//4),interpolation=cv2.INTER_AREA)
    return cv2.resize(diffuse(small,radius*.25),(w,h),interpolation=cv2.INTER_LINEAR)

def expose(image,volume,z,camera,a,extras=None,travel=None):
    h,w=image.shape[:2]
    # 色は linear-sRGB。発光を加えた部分にだけ、白飛びしない連続肩特性を適用。
    # 散乱エネルギーと透過率は同じ空間窓で積分し、細部の対比を保存する。
    sigma=w/1280.
    fog=volume[:,:,7]
    bound=np.minimum(z,350.)
    protect=cv2.dilate(bound,np.ones((3,3),'u1'))-cv2.erode(bound,np.ones((3,3),'u1'))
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
    dilated=cv2.dilate(depth,np.ones((5,5),'u1'))
    eroded=cv2.erode(depth,np.ones((5,5),'u1'))
    guard=np.clip(1.-(dilated-eroded)/np.maximum(.76,.182*depth),0,1)
    shift=volume[:,:,4:6]*guard[:,:,None]*(w/1280.)
    x,y=image_grid(w,h)
    base=stock.LIGHT[image[:,:,::-1]]
    refracted=cv2.remap(base,x+shift[:,:,0],y+shift[:,:,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    # 熱の屈折による錯乱円。レンズ側には少量の広角の散乱と近い柔らかな芯を残す。
    heat=np.linalg.norm(shift,axis=2)
    refracted+=(diffuse(refracted,.816)-refracted)*np.minimum(.41,.319*heat)[:,:,None]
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

def test(samples,version):
    s=OUT/'scene05/masterV6_01'
    dst=RESULT/version
    dst.mkdir(exist_ok=True,parents=True)
    assert version.isidentifier()
    reports=[]
    for f in samples:
        start=time.monotonic()
        row=read(s/f'frames/{f:04}.json')
        img=get(OUT/f'C/01/plates/{number(5,f):04}.png')
        # 静止画試験では低い旧カメラにも新しい推力時計を重ねて見比べる。
        a=max(128,f-SHIFT)
        v,c,z=shade(row,1280,720,a)
        o,r=expose(img,v,z,c,a)
        r.update(frame=f,elapsed=time.monotonic()-start)
        reports.append(r)
        assert cv2.imwrite(str(dst/f'{f:04}.png'),o)
        print(f,round(r['elapsed'],3),r['rays'],r['opaque'],r['clipped'],round(r['rms_refraction'],3),flush=True)
    dump(dst/'summary.json',reports)

if __name__=='__main__':test([int(t) for t in sys.argv[2].split(',')],sys.argv[1])
