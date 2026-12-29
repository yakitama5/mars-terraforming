"""近景では見えない画素未満の明滅を抑える。時間方向に画を混ぜず、線形表示光で画素に積分。"""
import numpy as np
from photocell import aperture
from stock import LIGHT

def display(c):
    a=np.clip(c,0.,1.)
    return np.rint(255.*np.where(a<=.0031308,12.92*a,1.055*a**(1./2.4)-.055)).astype('uint8')

def convolution(pixels, center, location, target, sigma):
    # 720pの点標本を、連続した受光面と480pの四角い画素で積分する。
    h,w=pixels.shape[:2]
    tw,th=target
    j,k=np.floor(center).astype(int)
    u,v=np.floor(location).astype(int)
    b=22
    left,top=j-b,k-b
    # 座標をいったん出力画素へ換算し、同じ焦点で正確な位置を取る。
    src=LIGHT[pixels[top:top+2*b,left:left+2*b]]
    x=(left+.5+np.arange(2*b)-center[0])*tw/w+location[0]
    y=(top+.5+np.arange(2*b)-center[1])*th/h+location[1]
    p=12
    a=u-p+.5+np.arange(2*p)
    d=v-p+.5+np.arange(2*p)
    X,Y=aperture(a,x,sigma),aperture(d,y,sigma)
    X/=X.sum(axis=1,keepdims=True)
    Y/=Y.sum(axis=1,keepdims=True)
    ans=np.stack([Y@band@X.T for band in src.transpose(2,0,1)],axis=2)
    return ans,(a-location[0]),(d-location[1]),(v-p,u-p)


def reduce_lamp(normal, native, center, xy, sigma=.54):
    h,w=normal.shape[:2]
    assert (h,w)==(480,854) and native.shape[:2]==(720,1280)
    filtered,x,y,(v,u)=convolution(native,center,xy,(w,h),sigma)
    # 鉄骨の遠い部分まで軟化させない。灯火の外で同じ露光の通常縮小に接続する。
    radius=np.hypot(y[:,None],x)
    t=np.clip((6.75-radius)/3.5,0.,1.)
    weight=(t*t*t*(10.+t*(-15.+6.*t)))[:,:,None]
    current=normal[v:v+len(y),u:u+len(x)]
    current[:]=display((1.-weight)*LIGHT[current]+weight*filtered)
    return normal
