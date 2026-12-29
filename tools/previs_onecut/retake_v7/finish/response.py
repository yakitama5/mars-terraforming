"""一度露光した原画への最終色決め。上映時計で連続補間し、現像済みの粒や画角を変えない。"""
import cv2
import numpy as np

# G, 暗部の持ち上げ, 中間調, 明部の圧縮, 彩度, 陰の青, 日向の琥珀, 広い起伏のコントラスト
TIMING=np.array([
    (1,    0.,   0., 0.,   0., 0.,  0., 0.),
    (76,  1.5,  .35, .2,-.008,.72, .62,.083),
    (241,  .8,  -.5, .4, .029,.40,1.88,.064),
    (462,  .8,  -.5, .4, .029,.40,1.88,.064),
    (578, 1.9,  .1,1.4,-.056,1.2, .94,.087),
    (713, 2.6,  .3,2.1,-.046,1.9,1.20,.104),
    (938, 3.4,  .3,2.2,-.038,1.9,1.13,.094),
    (1059,3.8,  .7,1.6,-.038,1.7,1.30,.084),
    (1119,9.5, 2.5,1.4,-.035,2.8, .55,.110),
    (1146,8.2, 1.8, .9,-.030,2.4, .60,.098),
    (1204,2.1,  .4, .6,-.044, .6, .38,.063),
    (1389,2.1,  .6, .6,-.039, .4, .42,.075),
    (1498,3.2, 1.1,2.9,-.051,1.4,-.28,.073),
    (1643,3.4, 1.2,2.7,-.055,1.6,-.42,.091),
    (1798,2.9, 1.1,2.7,-.066,1.3,-.34,.077),
    (1921,3.3, -.3,1.9,-.038,2.4, .67,.099),
    (2022,2.9, -.6,1.8,-.043,2.0, .71,.098),
    (2135,2.4,-1.2,2.3,-.047,2.1, .23,.106),
    (2224,2.4,-1.4,2.2,-.044,1.9, .18,.096),
    (2273, 0.,  0., 0.,   0., 0.,  0., 0.),
    (2296, 0.,  0., 0.,   0., 0.,  0., 0.),
    (2334,-.9, -.6,-.7,-.041, .8,-.14,.057),
    (2388,-.9, -.6,-.7,-.041, .8,-.14,.057),
    (2472,1.3, -.4, .3,-.012,1.3, .38,.074),
    (2659,1.4, -.2,1.1,-.026,1.4, .51,.076),
    (2767,3.1,  .5,1.8,-.049,1.4,-.22,.085),
    (2899,2.4, -.3,2.9,-.041,1.9,-.57,.117),
    (2996,1.9,  .6,1.2,-.021,1.3, .22,.106),
    (3091,1.2, 1.0, .7,-.044,1.1,-.93,.071),
    (3172,1.2, 1.0, .7,-.044,1.1,-.93,.071),
    (3200, 0.,  0., 0.,   0., 0.,  0., 0.)],dtype=float)


def ease(t):
    x=np.clip(t,0.,1.)
    return x*x*(3.-2.*x)


def preset(g):
    i=int(np.clip(np.searchsorted(TIMING[:,0],g),1,len(TIMING)-1))
    a,b=TIMING[i-1:i+1]
    return (a+(b-a)*ease((g-a[0])/(b[0]-a[0])))[1:]


def surround(y):
    # 3〜25pxのなだらかな起伏を主に扱う。粒子・星・白い輪郭には縁取りを付けない。
    h,w=y.shape
    small=cv2.resize(y,(w//4,h//4),interpolation=cv2.INTER_AREA)
    near=cv2.GaussianBlur(small,(0,0),.92)
    far=cv2.GaussianBlur(small,(0,0),4.6)
    variance=cv2.GaussianBlur(small*small,(0,0),4.6)-far*far
    relief=(near-far)/(1.+np.maximum(0.,variance)*.00061)
    return cv2.resize(relief,(w,h),interpolation=cv2.INTER_CUBIC)


def transform(bgr,g):
    lift,centre,high,sat,cool,warm,contrast=map(float,preset(g))
    if not any((lift,centre,high,sat,cool,warm,contrast)):
        return bgr.copy()
    b,gc,r=cv2.split(bgr.astype('f'))
    # 表示光の符号値で黒点・題字の白・星空を保持する。各色に別々のトーンカーブを掛けない。
    y=r*.2126+gc*.7152+b*.0722
    cover=ease((y-5.)/22.)*(1.-ease((y-215.)/34.))
    shadow=(1.-ease((y-40.)/89.))
    light=ease((y-113.)/90.)
    level=lift*shadow + centre*(1.-shadow-light) - high*light + contrast*surround(y)
    blue=cool*shadow-warm*light
    # 上下の色域境界は3色を同じ比率で扱い、新たな白飛び・黒つぶれを作らない。
    channels=b,gc,r
    changes=tuple(level+sat*(x-y)+k*blue for x,k in zip(channels,(1.,.086,-.628)))
    for x,delta in zip(channels,changes):
        edge=np.where(delta>0,254.-x,x-1.)
        cover=np.minimum(cover,np.maximum(0.,edge)/np.maximum(1.e-6,abs(delta)))
    final=cv2.merge([np.rint(x+cover*d).astype('uint8') for x,d in zip(channels,changes)])
    return final


def metrics(a,b):
    assert a.shape==b.shape==(720,1280,3) and a.dtype==b.dtype==np.uint8
    hi=int(np.sum((b==255)&(a!=255)))
    lo=int(np.sum((b==0)&(a!=0)))
    assert hi==lo==0,(hi,lo)
    d=cv2.absdiff(a,b)
    ya,yb=(cv2.cvtColor(m,cv2.COLOR_BGR2GRAY) for m in (a,b))
    return dict(mae=float(d.mean()),peak=int(d.max()),before=float(ya.mean()),after=float(yb.mean()),
                added_white=hi,added_black=lo,rms=float(np.std(yb)),before_rms=float(np.std(ya)))
