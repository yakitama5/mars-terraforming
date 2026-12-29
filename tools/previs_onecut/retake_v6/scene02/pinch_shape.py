"""柄を支える側から指先へかけて、巻き付きの角度と径を分けてほどく。"""
import numpy as np

def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3-2*t)

def weights(p,last):
    x,y,z=p.T
    # 終点が外へ動く母指と、掌の狭い領域でのみ効く示指。
    thumb=smooth((x-6)/20)*smooth((y-1)/7)*(last[:,1]>0)
    index=smooth((x-29)/4.7)*(last[:,1]<0)
    return index,thumb

def trajectory(p,last,t):
    x,y,z=p.T
    u,v=weights(p,last)
    phi=np.arctan2(y,-z)
    end=p+last
    turn=np.arctan2(end[:,1],-end[:,2])-phi
    turn=(turn+np.pi)%(2*np.pi)-np.pi
    r=np.hypot(y,z)
    growth=np.hypot(end[:,1],end[:,2])-r
    s=smooth((t-687.32)/1.38)
    release=smooth((t-688.008)/.268)
    front=smooth((phi+.58)/1.30)
    angle=phi+turn*s
    radius=r+growth*s*(front+(1-front)*release)
    radius+=.154*smooth((t-687.32)/.51)*(1-release)*smooth((16-r)/3)
    target=np.c_[last[:,0]*s,radius*np.sin(angle)-y,-radius*np.cos(angle)-z]
    palm=smooth((t-687.918)/.98)
    return u[:,None]*target+v[:,None]*last*palm


def bed(p,nail,keys,which):
    """末節を爪から腹まで回し、圧縮が解けた部分の円弧を展開する。"""
    x,y,z=p.T
    preload=tension(p,keys[-1])
    for finger in which:
        center=(-46,-17,17,48)[finger]
        plate=(nail>.14)&(abs(x-center)<10)&(z<1)
        origin=p[plate].mean(0)
        u=p-origin
        # 握りの角度と軸からの距離で、腹と背の曲げを分ける。
        phi=np.arctan2(y,-z)
        k=smooth((np.hypot(y,z)-14)/16)
        weight=(abs(x-center)<20)*(np.searchsorted([-31.6,-3,30],x)==finger)*smooth((y+27)/17)*(keys[-1,:,1]<-5)*np.where((y<0)&(z>0),smooth((11-z)/10)*smooth((-keys[-1,:,1]-5)/5),z<5)
        # 小指と薬指がつながる水かきは、互いの回転を混ぜず元の動きを保つ。
        web=1.-smooth((19-abs(x+31.65))/17.5)*smooth((5-y)/22)*smooth(np.hypot(y,z)/21)
        weight*=web
        radius=np.hypot(z,y)
        fit=(abs(phi+1.14)<.185)&(abs(x-center)<5)&(radius<12.35)
        valid=(weight>0)&(phi>-2.6)
        ctrl=keys[:,plate,:]
        left,_,right=np.linalg.svd(u[plate].T@(u[plate]+ctrl-ctrl.mean(1)[:,None,:]))
        left[:,:,2]*=np.linalg.det(left@right)[:,None]
        rot=left@right
        end=.94*np.arctan2(rot[:,1,2],rot[:,1,1])
        anchor=p[fit,1:].mean(0)
        angle=np.arctan2(anchor[0],-anchor[1])
        q=anchor+keys[:,fit,1:].mean(1)
        opened=smooth((-end[:,None,None]-.97)/1.19)
        # 重み付き回転。中節と末節の中心線を長さ方向には伸ばさない。
        start=end*.30
        s=np.linspace(-2.65,2.15,240)
        neutral=25.
        def axis(t):
            return np.stack([np.sin(t),-np.cos(t)],axis=-1)
        def bend(a):
            return start[:,None]+(end-start)[:,None]*np.clip((a+1.14)/1.74,0.,1.)
        ds=s[1]-s[0]
        def path(a):
            t=np.clip((np.atleast_1d(a)-s[0])/ds,0,len(s)-1.01)
            i=t.astype(int)
            return integral[:,i]+(t-i)[None,:,None]*(integral[:,i+1]-integral[:,i])
        steps=np.diff(axis(s),axis=0)*neutral
        theta=bend(s[:-1]+ds*.5)
        integral=np.cumsum(np.stack([steps[:,0]*np.cos(theta)-steps[:,1]*np.sin(theta),steps[:,0]*np.sin(theta)+steps[:,1]*np.cos(theta)],2),axis=1)
        integral=np.pad(integral,((0,0),(1,0),(0,0)))
        ph=phi[valid];rr=radius[valid]
        stem=q+(neutral-np.linalg.norm(anchor))*axis(angle+bend(angle)[:,0])
        dst=stem[:,None,:]+path(ph)-path(angle)+(rr-neutral)[None,:,None]*axis(ph+bend(ph))
        dst+=opened*(np.array([5.42 if finger>=2 else 2.25,1.])*(1-k[valid,None])+np.array([-2.,-3.7])*k[valid,None])*smooth((.68-ph)/1.84)[None,:,None]
        bulk=smooth((ph+1.35)/.87)*smooth((.64-ph)/.93)
        dst[:,:,0]+=opened[:,:,0]*bulk*(-3.8+5.0*k[valid])
        dst[:,:,1]+=opened[:,:,0]*bulk*(-.55+.9*k[valid])
        # 一様三次スプラインによる爪の回転収縮を先に補償する。
        count=len(keys)
        mat=np.eye(count)*4+np.eye(count,k=1)+np.eye(count,k=-1)
        mat[-1,-1]=5
        turn=np.stack([np.cos(end)-1,np.sin(end)],axis=1)
        a,b=(np.linalg.solve(mat,6*turn)-turn).T
        basis=p[valid,1:]-origin[1:]
        adjust=a[:,None,None]*basis+b[:,None,None]*basis[:,::-1]*[-1,1]
        dst+=adjust*smooth((ph-.12)/.51)[None,:,None]
        alpha=smooth((ph+1.49+.45*(1-k[valid]))/(1.09+1.03*k[valid]))*weight[valid]
        keys[:,valid,1:]+=(dst-p[valid,1:]-keys[:,valid,1:])*alpha[None,:,None]
        keys[:,valid,0]+=(ctrl.mean(1)[:,0,None]-keys[:,valid,0])*alpha[None,:]
        opened=keys[:,valid]+p[valid]
        r1=np.linalg.norm(opened[:,:,1:],axis=2)
        lift=.21*smooth((-end[:,None]-.09)/.63)*smooth((-ph-.92)/.51)*smooth((15-rr)/2.5)*smooth((19-r1)/4.)*weight[valid]
        keys[:,valid,1:]+=lift[...,None]*opened[:,:,1:]/r1[...,None]
        dep=smooth((np.linalg.norm(opened[:,:,1:],axis=2)-12.6)/8.)
        soft=smooth((ph+1.93)/.82)*smooth((.65-ph)/.55)*weight[valid]*smooth((29-rr)/15)*smooth((16-abs(x[valid]-center))/5)
        keys[:,valid,0]-=.155*dep*soft*(x[valid]-center)
        keys[:,valid]-=smooth(-end[:,None,None]/1.87)*preload[valid]
    return keys


def tension(p,last):
    """握りの間に寄った腹と、張った背の皮膚を周方向に滑らせる。"""
    x,y,z=p.T
    r=np.hypot(y,z)
    phi=np.arctan2(y,-z)
    shift=np.zeros(len(p))
    for low,high,c in [(-65,-31.6,-46),(-31.6,-3,-17),(-3,30,17),(30,69,48)]:
        side=smooth((15-abs(x-c))/6)*(x>low)*(x<=high)
        pad=.128*smooth((phi+1.23)/1.56)*smooth((1.57-phi)/1.18)
        top=.061*np.exp(-((phi+.8)/.42)**2)-.067*np.exp(-((phi-.09)/.32)**2)
        base=smooth((y+27)/14)*smooth((phi+1.64)/.68)*smooth((5-z)/4)
        shift+=base*side*(pad*smooth((24-r)/9)+top*smooth((r-23)/10)*smooth((.81-phi)/.39))
    shift*=smooth((-last[:,1]-5)/4)*smooth((41-r)/3)
    # 関節が曲がると谷間の肌が柄から少し離れる。
    wrinkle=.46*np.exp(-((phi+.69+.002*x)/.115)**2)+.25*np.exp(-((phi+.39+.001*x)/.097)**2)
    relax=wrinkle*smooth((16-r)/3)*smooth((-last[:,1]-5)/4)*smooth((shift-.003)/.012)
    edge=r+relax
    return np.c_[shift*0.,edge*np.sin(phi+shift)-r*np.sin(phi),r*np.cos(phi)-edge*np.cos(phi+shift)]
