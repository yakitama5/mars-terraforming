"""アーチを通して見える星空。海と同じ月面投影と星野を使う。"""
from math import sin
import numpy as np
from sea.sky import points,lunar_surface,clouds
from develop import pixels,mat,mix,blur,fade
from register import project
from optics.path import EARTH,ROLL
from clock9 import smooth


def objective_glow(g,camera,width):
    """対物の奥に入射する月光。筒に遮られた範囲は受け側で透過率を掛ける。"""
    if not 2250<g<2283:
        return 0.
    weight=smooth(2250.,2258.,g)*smooth(2283.,2276.,g)
    u,v,d=camera['objective']
    r=max(1.,abs(camera['objective_edge'][0][1]-v))
    x,y=pixels(width)
    radial=((x-u)**2+(y-v)**2)/(r*r)
    # 接眼の軸が重なると、ガラスの反射より先に月像の明るい芯を拾う。
    # 瞳は少し遠のいて見える。芯の細いまま消えないよう対物側の露光に渡す。
    center=smooth(2254.,2268.,g)
    coc=.298+.145*center
    luminosity=.824*np.exp(-radial/coc**2)+.176*np.exp(-radial/.682)
    gain=1.+.031*center+.149*smooth(2266.,2276.,g)
    return (gain*weight*luminosity)[...,None]*mat([178.,164.,151.])


def wick_image(bg,rgba,exposed):
    """窓の前で燃える気体は不透明度ゼロでも自発光する。夜空に入射光を足す。"""
    alpha=rgba[:,:,3:]/255.
    image=mix(bg,rgba[:,:,:3],alpha)
    # 窓辺の記録台の燭芯。直射に限り処理する（夜空に抜ける本棚や袖の縁は除外）。
    tf=mat(exposed["matrix"])
    point=(mat([1.384,-.155,1.2282])-tf[:3,3])@tf[:3,:3]
    if point[2]>=-.04:
        return image
    scale=-1280.*exposed["focal"]/exposed["sensor"]/point[2]
    dx,dy=exposed.get('shift',(0.,0.))
    u=640.+scale*point[0]-1280.*dx
    v=360.-scale*point[1]+1280.*dy
    x,y=pixels(rgba.shape[1])
    support=fade(.051,.033,np.hypot(x-u,y-v)/scale)
    # 透明背景の発光はPNGのRGBに残る。露光後なのでガンマ2近似で光を足し、
    # 棚の境界は赤成分の立ち上がりだけを拾って、蝋や木の縁取りを防ぐ。
    weight=support*fade(26.,122.,rgba[:,:,2])
    on_sky=np.hypot(bg*(1.-alpha),rgba[:,:,:3])
    result=mix(image,on_sky,weight[...,None])
    # アルファで割った極小被覆の画素が白く浮く。発光域で被覆が変わる線だけを
    # 燭芯での錯乱円に合わせる。小さな画寸で同じ処理が過剰にならないようにする。
    sigma=.0021*scale*rgba.shape[1]/1280.
    matte=alpha[:,:,0]
    crossed=blur(matte,sigma)
    edge=weight*fade(.001,.204,np.minimum(crossed,1.-crossed))
    # ほぼ透明な場所の白い量子化ノイズは、被覆が確かな両側から色を戻す。
    trust=1.-fade(.0005,.022,matte)*fade(.36,.044,matte)
    # 燃える芯の微小な粒がアルファ8bitの丸めで0になっても、クリップした
    # 白だけを除外する。磨き板や燭台のハイライトに干渉させない。
    trust*=1.-support*fade(.28,.046,matte)*fade(188.,245.,np.min(rgba[:,:,:3],axis=2))
    edge=np.maximum(edge,weight*(1.-trust))*fade(.996,.681,matte)
    total=blur(trust,sigma)[...,None]
    weighted=blur(result*trust[...,None],sigma)/np.maximum(.036,total)
    return mix(result,weighted,edge[...,None]*fade(.056,.31,total))


def frame(g,rgba,camera):
    h,w=rgba.shape[:2]
    if rgba[:,:,3].min()>=255.:
        return rgba[:,:,:3].copy()
    x,y=pixels(w)
    exposed=camera["exposure"]
    rot=mat(exposed["matrix"])[:3,:3]
    mm=exposed["focal"]
    focal=1280.*mm/exposed["sensor"]
    moon=mat(camera["moon"])
    right=np.cross(moon,mat([0.,0.,1.]))
    right/=np.linalg.norm(right)
    top=np.cross(right,moon)
    basis=np.stack((right,moon,top),axis=0)@rot
    u,v=(x-640.)/focal,(360.-y)/focal
    inverse=1./np.sqrt(1.+u*u+v*v)
    xd,forward,zd=[(r[0]*u+r[1]*v-r[2])*inverse for r in basis]
    zenith=forward*moon[2]+zd*top[2]
    # 窓の外も海で使った天球。月の高度と厚い石のアーチの見切れを共有する。
    bg=mat([21.,11.,7.])+np.exp(-np.maximum(0.,zenith)*4.9)[...,None]*mat([33.,26.,19.])
    eye=[exposed['matrix'][k][3] for k in range(3)]
    view=dict(view=dict(rotation=rot.tolist(),focal=focal,center=(.5,.5),eye=eye),
              moon=moon.tolist(),ship_x=706.)
    stars=points(view,w)
    bg+=(stars*fade(.0,.142,zenith)*2.19)[...,None]*mat([1.,.93,.89])
    # 筒に合焦すると窓の月は背景に退く。ガラスの内側の像と明るさを競わせない。
    bearing=smooth(2232.,2249.,g)
    radius=sin(.055)
    # 広角で端に寄った月の半径を、実際の光軸から接平面へ戻す。
    along=np.clip(-basis[1,2],.48,1.)
    ux,uz=-basis[0,2],-basis[2,2]
    off=(ux*xd+uz*zd)*(.94/(along*(1.+along)))
    a,b=(xd+ux*off)/radius,(zd+uz*off)/radius
    k=np.hypot(a,b)+2.*(forward<0.)
    # 遠くの薄雲を月の下と外側に置く。月面形状は覆い隠さない。
    if g<2154 or 2231<=g<=2265:
        (cover,sun,cirrus,altitude),(bank,scatter)=clouds(g,view,w)
        opening=fade(.0,.28,zenith)*.36+.64
        side=fade(1.11,3.17,k)*fade(.47,.11,zenith)
        dust=fade(.01,.178,zenith)*cover*(.149+.219*side)
        low=np.maximum(.0,bank)*fade(.0,.62,forward)*(.18+.471*side)
        bg+=((.287*cirrus+.53*sun+dust+.43*low+.724*scatter*low)*opening)[...,None]*mat([30.,25.,19.])
    air=np.exp(-k*.453)+.424*np.exp(-np.square((k-1.02)/.41))
    bg+=air[...,None]*mat([53.,46.,37.])*(1.-.52*bearing)
    if k.min()<1.06:
        sample=project(lunar_surface(),(a,b),(*EARTH[:2],EARTH[2]+ROLL,*EARTH[3:]))
        disk=np.clip(201.+1.083*(sample.astype("f")-149.),122.,253.)-12.*k**6
        moonlight=disk[...,None]*mat([1.014,1.007,.982])
        bg=mix(bg,moonlight*(1.-.228*bearing),fade(1.023,.976,k)[...,None])
    coc=mm*mm*w/(exposed["sensor"]*exposed["stop"]*max(50.,1000.*exposed["focus"]-mm))
    bg=blur(bg,min(10.,max(.71*w/1280.,coc*.221)))
    if 2226<=g<=2265:
        # 背景の実際の月を対物の奥の像と重ねない。入射瞳の範囲で露光を切り替える。
        u,v,d=camera['objective']
        r=abs(camera['objective_edge'][0][1]-v)
        rho=np.hypot(x-u,y-v)/max(1.,r)
        bg=mix(bg,objective_glow(g,camera,w),(fade(1.16,.89,rho)*fade(2247.,2258.,g))[...,None])
    if 2011<=g<=2026:
        return wick_image(bg,rgba,exposed)
    return mix(bg,rgba[:,:,:3],rgba[:,:,3:]/255.)
