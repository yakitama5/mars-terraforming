"""靴を押した体積と、竿の側方へ押し出された粉。光とカメラの遮蔽を独立に数える。"""
import numpy as np
from ground import field,rows,smooth,tread,topo,HOME,dump,read


def cast(a,z,tone,base):
    # 旧版の底を掘り下げず、元の層を取り出してから別の靴型を押す。
    z0=base['z'].copy()
    removed=np.zeros_like(z0)
    tread(a,removed,np.zeros_like(z0),(.355,.077),-1.64,174)
    z0-=removed
    iy=rows(a,-.127,.28)
    ix=rows(a,.102,.588)
    x,y=a[None,ix]-.355,a[iy,None]-.077
    angle=-1.64
    u=x*np.cos(angle)+y*np.sin(angle)
    v=y*np.cos(angle)-x*np.sin(angle)
    chip=field(175,x,y,.005)
    slip=field(174,x,y,.017)+.34*chip
    outline=((abs(u)/(.074+.006*np.tanh(22*v)))**3.1+(abs(v)/.153)**3.1)**(1/3.1)
    rim=outline+.038*slip+.013*field(176,x,y,.0026)
    from_sun=np.clip((.663*x+.586*y)/.093,-1.,1.)
    # 前縁にせり上がった粉を回収し、踵で奥に小さく押し返した不揃いな縁を残す。
    fore=smooth((u-.009)/.067)
    wall=1.-smooth((rim-.873)/(.166+.149*fore))
    ribs=np.cos((v+.00178*slip+.046*abs(u))*271.)
    rib=smooth((ribs+.26)/.485)
    intact=1.-smooth((rim-.806)/.128)
    # 硬く締まった面には薄い粉が滑り込む。溝底の片側だけが欠ける。
    chips=field(455,x,y,.0033)
    deep=np.clip(.93+.122*slip+.23*chips+.14*np.sin(115.*v+.45),.51,1.)
    groove=deep*intact*rib
    shoulder=np.exp(-((rim-1.098)/(.102+.097*fore))**2)
    crown=shoulder*np.clip(.84+.27*slip+.157*chip+.18*from_sun,.13,1.31)*(1.-.913*fore)
    # 溝の後壁が光を受けるよう、荷重が抜ける側を高く残す。谷の深さは約10〜17mm。
    sunk=wall*(.0093+.00273*np.cos((v+.087)*15.)+.0013*fore-.0026*from_sun)
    plane=z0[iy,ix]
    import cv2
    fine=plane-cv2.GaussianBlur(plane,(0,0),1.77)
    settled=plane-.694*fine+.000105*chips+.0057*crown-sunk-.00541*groove
    # 圧密の差を暗い壁に残す。実際に遮蔽するのは変位させたポリゴン。
    albedo=.027*slip+.017*chip-.058*wall-.193*groove+.057*crown
    fade=1.-smooth((rim-1.178)/.269)
    z[iy,ix]+=fade*(settled-z[iy,ix])
    tone[iy,ix]+=fade*(albedo-tone[iy,ix])
    return dict(cast_depth_mm=float(1000*np.max(plane-settled)),groove_mm=float(5.41*np.max(groove)),
                area_cm2=float(1e4*np.trapezoid(np.trapezoid(wall,x=a[ix],axis=1),x=a[iy])))


def ridge(a,z):
    # 一様な輪をやめ、片側にできた堆積扇へ、もう一方は細い逆流として置く。
    core=rows(a,-.076,.076)
    v=a[core]
    x,y=v[None,:],v[:,None]
    r=np.hypot(x,y)
    edge=field(449,x,y,.0074)
    ripple=field(450,x,y,.0039)
    chip=field(451,x,y,.0016)
    # 正面への稜線と、後方の短い崩れ。頂点の左右で勾配が変わる。
    along=.674*x-.739*y
    across=.739*x+.674*y
    s=along-.036-.00238*edge-.00113*ripple
    h=across-.014-.0052*np.cos(141.*along)-.00297*edge-.00226*ripple
    u=s/.026
    w=h/np.where(h<0.,.043,.021)
    envelope=np.hypot(u,w)
    bank=np.maximum(0.,1.-envelope)
    openwork=np.exp(-((s+.0005)/.020)**2-((h+.014)/.021)**2)
    drift=np.exp(-((x+.024+.38*y)/.017)**2-((y+.009)/.027)**2)
    skirt=np.exp(-((r-.022-.0031*edge)/.0104)**2)
    texture=.94+.138*edge+.10*ripple+.026*chip
    lifted=(.027*bank+.0078*openwork+.0054*drift+.0031*skirt)*texture
    lifted*=smooth((r-.009)/.013)*(1.-smooth((r-.059)/.0158))
    # 支給された旗竿の断面の外接楕円から排除量の目安を出す（断面が歪むため上限として記録）。
    p=np.load(HOME/'survey01/flag.npy')
    bins=np.linspace(0.,.22,51)
    area=[]
    for lo,hi in zip(bins,bins[1:]):
        q=p[(p[:,2]>=lo)&(p[:,2]<=hi),:2]
        if len(q)<3:continue
        area.append(((lo+hi)*.5,np.pi*np.max(np.linalg.norm(q,axis=1))**2))
    approx=1.e6*np.trapezoid(*np.array(area).T[::-1])
    amount=1.e6*np.trapezoid(np.trapezoid(lifted,x=v,axis=-1),x=v)
    assert 21.<amount<98. and amount<approx*1.2,(amount,approx)
    j,i=np.unravel_index(np.argmax(lifted),lifted.shape)
    info=dict(bulk_cc=float(amount),shaft_envelope_cc=float(approx),crest_mm=[float(1.e3*t)for t in (v[i],v[j],lifted[j,i])])
    return lifted.astype('f'),info


def views(a,z,reference):
    # 中央の35×130mmを採取し、アイポイントと太陽に向かう光線を別々にたどる。
    probe=topo.Floor.__new__(topo.Floor)
    probe.a,probe.z,probe.settled=a,z,z
    y,x=np.mgrid[.060:.0941:.001,.290:.4191:.001].reshape(2,-1)
    h=probe.sample(x,y)
    pos=np.stack((x,y,h),axis=-1)
    eye=np.array(read(reference)['camera']['camera_world'])[:3,3]/14.5
    result={}
    for tag,ray in [('camera',eye-pos),('sun',np.broadcast_to(-topo.sun(),pos.shape))]:
        r=ray/np.linalg.norm(ray[:,:2],axis=-1)[:,None]
        peak=np.full_like(h,-1.)
        for grid in np.arange(0.,.179,.012):
            offsets=(grid+np.arange(1,49)*.00025)[None,:,None]
            points=pos[:,None,:]+r[:,None,:]*offsets
            height=probe.sample(points[...,0],points[...,1])
            peak=np.maximum(peak,(height-points[...,2]).max(axis=1))
        result[tag]=dict(samples=len(x),obscured=float(np.mean(peak>.00001)),
                         median_positive_mm=float(1000.*np.median(peak[peak>.00001])))
    return result
