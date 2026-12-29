"""草原の上空。狭い暗線だけを周囲の散乱光と照合し、地平と輪郭を保護する。"""
import cv2
import numpy as np


def recover(source, f):
    h,w=source.shape[:2]
    if not (371<=f<521 or 576<=f<=721):
        # 足が画面を覆う時間は輪郭の外側にも長い毛がなびくため、全域で原画の光を保つ。
        return source,[]
    scale=w/1280.
    stop=round(152*scale)
    a=source[:stop].astype('f')
    b,g,r=cv2.split(a)
    sky=((b>164)&(g>91)&(r>25)&(b-g>29)&(g-r>32)&(b-r>81)).astype('f')
    z=round(11*scale)
    border=cv2.erode(sky,np.ones((z*2+1,z*2+1),'u1'))
    def smooth(x):
        return cv2.GaussianBlur(x,(0,0),10*scale,borderType=cv2.BORDER_REFLECT_101)
    k=np.maximum(smooth(sky),.01)
    average=smooth(a*sky[:,:,None])/k[:,:,None]
    gap=average-a
    y=gap@[.0722,.7152,.2126]
    dark=(y>2.15)&(border>0)&(np.min(gap,axis=2)>.7)
    n,ids,stats,_=cv2.connectedComponentsWithStats(dark.astype('u1'),8)
    use=np.zeros(n,dtype='u1')
    found=[]
    for i,(x,t,dx,dy,count) in enumerate(stats[1:],1):
        if x<z or x+dx>w-z:continue
        if count<34*scale**2 or dy<15*scale or dy<.69*dx or min(dx,dy)>45*scale or t+dy>=stop-2*z:
            continue
        box=np.s_[t:t+dy,x:x+dx]
        active=ids[box]==i
        peak=float(np.percentile(y[box][active],95))
        if peak<4.7 or peak>26 or max(dx,dy)>90*scale:continue
        if np.min(border[box])<.5:continue
        use[i]=1
        found.append([int(v)for v in (x,t,dx,dy,count)]+[round(peak,2)])
    if not found:return source,[]
    # 推定に使うのは同じ画面の空。線とその縁、雲の明るい芯を除外する。
    mask=use[ids].astype('f')
    zone=cv2.dilate(mask,np.ones((5,5),'u1'))*border
    known=sky*(1-zone)*(np.abs(y)<4.5).astype('f')
    scattering=smooth(a*known[:,:,None])/np.maximum(smooth(known)[:,:,None],.06)
    correction=scattering-a
    weight=np.clip((correction@[.0722,.7152,.2126]-.55)/2.6,0,1)
    weight*=weight*(3-2*weight)
    opacity=cv2.GaussianBlur(zone,(0,0),.94*scale)*weight*border
    out=source.copy()
    out[:stop]=np.clip(np.rint(a+np.clip(correction,0,20)*opacity[:,:,None]),0,255)
    return out,found
