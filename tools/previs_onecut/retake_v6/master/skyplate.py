"""光線と球の接線を使って薄い大気と地球の月暈を分ける。形状・星・題字の位置は動かさない。"""
from timeline import *
from functools import lru_cache
import numpy as np
import nanokit

nanokit.enable()
import lensfilm as kit

TAKE1=BASE/'assets/v4_retake_assets/scene01/final01'
STATE=read(TAKE1/'end_state.json')
OLD_CAMERA={r['frame']:r for r in read(TAKE1/'camera.json')['rows']}
MOTION=read(OUT/'atmosphere/mars.json')
assert MOTION['version']=='5.3.1' and len(MOTION['rows'])==166
assert STATE['mars_radius']==17400
assert len(OLD_CAMERA)==719

def smoothstep(a,b,x):
    u=np.clip((x-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)


@lru_cache(maxsize=2400)
def sightline(s,f):
    meta=prior()[OLD[s-1]+f-1]
    p=(BASE/meta['input']).with_suffix('.json')
    witness=read(p)
    assert witness['sha256']==meta['input_hash']
    if s==7:
        scene=witness['state']['view']
        matrix=np.array(scene['actual']['Mars']['matrix'])
        center=matrix[:3,3]
        radius=STATE['mars_radius']*np.linalg.norm(matrix[:3,0])
        cam=scene['camera']
    elif s==2:
        r=MOTION['rows'][f]
        assert r['f']==f and not r['Mars']['hidden']
        matrix=np.array(r['Mars']['matrix'])
        assert np.max(abs(matrix-r['Mars_atmosphere']['matrix']))<.005
        center=matrix[:3,3]
        radius=STATE['mars_radius']*np.linalg.norm(matrix[:3,0])
        cam=witness['camera']
    elif s==1:
        center=STATE['mars_center']
        cam=witness.get('camera',OLD_CAMERA.get(f))
        radius=STATE['mars_radius']
    else:
        assert s in (3,4)
        center=witness['sky']['center']
        radius=witness['sky']['radius']
        cam=witness['camera']
    assert max(map(abs,cam.get('shift',[0,0])))==0.
    inv=np.linalg.inv(cam['camera_world'])
    axis=(inv@np.r_[center,1.])[:3]
    length=np.linalg.norm(axis)
    assert length>radius>0.
    return axis/length,radius/length,cam['lens_mm']/cam['sensor_mm'],sha(p)


def match_mars(f,scene):
    """再撮影した最終章で、露光ごとに大気の光線と実際の球・カメラを照合する。"""
    expected,ratio,scale,record=sightline(7,f)
    camera=scene['camera']
    pose=np.array(scene['actual']['Mars']['matrix'])
    center=(np.linalg.inv(camera['camera_world'])@pose[:,3])[:3]
    radius=STATE['mars_radius']*np.linalg.norm(pose[:3,0])
    dist=float(np.linalg.norm(center))
    assert 0.<radius<dist and not any(camera['shift'])
    errors=np.array([np.max(abs(expected-center/dist)),abs(radius/dist-ratio),
                     abs(camera['lens_mm']/camera['sensor_mm']-scale)])
    assert errors.max()<1.e-6,(f,errors)
    return dict(geometry=errors.tolist(),registration=record)

def surface(s,f,h,w,log=None):
    axis,rs,ratio,receipt=sightline(s,f)
    focal=w*ratio
    c=np.sqrt(1.-rs*rs)
    y,x=np.ogrid[:h,:w]
    x=(x.astype('f')+.5-w*.5)/focal
    y=(h*.5-y.astype('f')-.5)/focal
    dot=(axis[0]*x+axis[1]*y-axis[2])/np.sqrt(1.+x*x+y*y)
    radius=focal*rs/c
    if log is not None:
        log.update(angle=float(np.degrees(np.arcsin(rs))),axis=axis.tolist(),source=receipt,
                   radius_px=float(radius),center_px=[.5*w-focal*axis[0]/axis[2],.5*h+focal*axis[1]/axis[2]])
    # 天体本体の接線から内側を正に取る。画面外の中心でも輪郭が歪まない。
    return ((dot-c)*focal/rs).astype('f'),float(radius)


def model(lin,y,s,f,log=None,actor=None):
    g=number(s,f)
    earth=film.smooth(g,1146,1183)*(1.-film.smooth(g,1613,1633))
    mars=(film.smooth(g,117,191)*(1.-film.smooth(g,483,515))+
          film.smooth(g,3353,3387)*(1.-film.smooth(g,3598,3600)))
    amount=earth+mars
    if amount<=0:return lin,1.
    h,w=y.shape
    depth,radius=surface(s,f,h,w,log)
    if log is not None:log.update(kind='moon'if earth else 'mars',weight=amount)
    if not earth and np.max(depth)<-radius:return lin,1.
    if earth:
        import skylight
        given,guard=skylight.moon(lin,y,s,f,depth,radius,earth,log,actor)
    else:
        # 測量で得た外気の半径は地表半径の1.014倍。夜側を再発光させず、日向側でのみ
        # 外気→表層の白い段を減衰させる。赤い砂塵が作る光学厚は長い接線ほど増す。
        d=depth/radius
        # 接線上は地表の照度も低くなる。直下の赤土を有限の立体角で積分し、
        # 原板の空気光が局地の地表光を上回る分だけを減衰。地表に暗い同心円を作らない。
        inside=smoothstep(.001,.017,d)
        width=radius*.0194
        total=cv2.GaussianBlur(inside,(0,0),width)
        ground=cv2.GaussianBlur(lin*inside[:,:,None],(0,0),width)/np.maximum(.014,total[:,:,None])
        ground_y=ground@kit.LUMA
        mask=smoothstep(-.023,-.014,d)*(1.-smoothstep(-.001,.014,d))
        # 暗転中の露光値に対して相対測光。元の暗転を持ち上げず、減衰率だけを保つ。
        stop=.5+.5*np.cos(np.pi*np.clip((f-533.)/27.,0.,1.)) if s==7 else 1.
        scale=max(.001,((stop+.055)/1.055)**2.4)
        sun=smoothstep(.057,.323,y/scale)*smoothstep(.004,.087,ground_y/scale)
        dust=mask*sun*mars
        shift=smoothstep(-.020,.002,d)
        correction=np.array([.889,1.,1.043],'f')
        factor=(.257+.632*shift)*dust
        if s==2:
            # 炎の白い芯が縁と重なる領域では、表層だけを暗くしない。
            factor*=1.-.391*film.smooth(f,108,129)*smoothstep(.43,.741,ground_y)
        excess=np.maximum(lin-ground,0.)
        given=lin-factor[:,:,None]*correction*excess
        if s==7:
            # 晨昏線で地表と外気の影の向きが切り替わる。外気が地表より暗い時にも
            # 接線上での一回散乱を含め、日没側の地表輝度へ連続につなぐ。
            # 赤い面の平均を光源として、完全な夜、背後の星、明るい題字は露光し直さない。
            # 点ごとの明るさでなく、接線より内側から積分した地表光で夕暮れを検出。
            # 大気の最上端から地表の接線までの弦を求め、光路長に応じて散乱を飽和させる。
            # 星の青い高周波の余剰だけを最後に戻す。これで暗い星の輪郭に穴があかない。
            # 大きな面積で積分すると、夜側にも昼の色が回り込む。
            # 地表へ向かう法線に沿って接線のすぐ内側へ再投影し、各方位の照度を決める。
            gy,gx=np.gradient(depth)
            offset=(max(.89,.0046*radius)-depth)/np.maximum(gx*gx+gy*gy,.13)
            dx=np.arange(w,dtype='f')[None,:]+gx*offset
            dy=np.arange(h,dtype='f')[:,None]+gy*offset
            near=cv2.remap(cv2.GaussianBlur(lin,(0,0),max(.47,.0025*radius)),dx,dy,
                           cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            local=near*.957+ground*.043
            light=local@kit.LUMA/scale
            phase=smoothstep(.0007,.014,light)*(1.-smoothstep(.092,.181,light))
            shell=smoothstep(-.0149,-.01165,d)*(1.-smoothstep(.0006,.0069,d))
            path=np.sqrt(np.clip((.014+d)/.014,0.,1.))
            transmission=np.exp(-1.78*path)
            strength=.991*mars*shell*phase
            source=local*(.193+.966*(1.-transmission))[:,:,None]
            starlight=np.maximum(lin[:,:,2]-lin[:,:,0],0.)
            source+=starlight[:,:,None]*np.array([.264,.705,1.],'f')
            given+=strength[:,:,None]*(source-given)
            if log is not None:
                log.update(dusk_pixels=int((strength>.05).sum()),dusk_max=float(strength.max()))
        guard=1.-.99*mars*(1.-smoothstep(.011,.051,np.abs(d)))
    if log is not None:
        log.update(mean_delta=float(abs(lin-given).mean()),minimum=float(given.min()),
                   maximum=float(given.max()),kept=int(np.count_nonzero(guard>.998)))
    return given.astype('f'),guard


def expose(bgr,s,f,report=None):
    rgb=bgr[:,:,::-1]
    from stock import LIGHT
    light=LIGHT[rgb]
    image,_=model(light,light@kit.LUMA,s,f,report)
    return kit.to8(kit.display(image,kit.VIEW))[:,:,::-1].copy()
