"""航海の単位は m・秒。船と一緒に進む座標で、外洋の波と船の応答を求める。"""
import math
import numpy as np

SPEED = 3.92
DRAFT = 5.57
# 波長、振幅、進行方位、位相。深水波の分散関係で大きなうねりと細波を分ける。
COMPONENTS = [(43.,.535, -156,1.18),(23.,.286, -64,.6),(14.,.21, 16,1.06),
              (9.2,.14, -127,.18),(6.1,.096,-84,3.61),(3.6,.064,37,1.82),
              (1.81,.033, -107,5.06),(.99,.014, -69,.57),(.62,.0094, -132,4.3)]


def modes():
    for lam,a,az,ph in COMPONENTS:
        k=math.tau/lam
        u,v=math.cos(math.radians(az)),math.sin(math.radians(az))
        yield k*u,k*v,k*u*SPEED-math.sqrt(9.81*k),a,ph


def time(f):
    return (f-1.)/30.-3.


def level(x,y,t,swell=False):
    z=0.
    for k,h,w,a,p in modes():
        if swell and a<.08:
            continue
        z += a*np.sin(k*x+h*y+w*t+p)
    return z


def body(t):
    # 慣性により波よりやや遅れて持ち上がる。船首と船尾、舷側の平均を使う。
    aft,mid,bow=[level(x,y,t-.26,True) for x,y in [(-9.,0.),(0.,0.),(9.,0.)]]
    heel = .032*math.sin(2.1*t+.3)+.012*math.sin(3.1*t)-.036
    trim = math.atan2(.72*(aft-bow),18.)+.004*math.sin(3.*t)
    # 載荷時の喫水を基準より31 cm下げ、船尾側をさらに約15 cm沈める。
    return (.32*aft+.36*mid+.32*bow-.31,heel,trim-.0107)


def half_beam(x):
    return np.interp(x,[-15.,-13.8,-12.,-10.,-7.,-2.,1.,3.,6.,8.,9.,10.,11.,11.6,12.],
                    [.01,1.23,2.03,2.82,3.61,4.29,4.4,4.37,4.13,3.62,3.06,2.16,.57,.01,0.])


def track(x,y):
    """船首の盛り上がり、舷側の水、航跡。泡と飛沫も同じ波面を参照する。"""
    v = np.abs(y)
    d = np.maximum(11.64-x,0.)
    beam = half_beam(x).astype("f")
    near = np.exp(-((x-9.7)/3.28)**2-((v-beam-.35)/.78)**2)
    apex = np.exp(-((x-11.54)/.74)**2-(v/.85)**2)
    diverge = (v-.319*d-1.08)
    bow = np.exp(-np.abs(diverge)*.67-d*.045)*np.sin(diverge*2.53+.142*d)*np.clip(d*.34,0.,1.)
    after = np.maximum(-x-11.7,0.)
    run = v-.34*after-1.68
    wake = np.sin(2.21*run)*np.exp(-np.abs(run)*.47-after*.06)*np.clip(after*.61,0.,1.)
    s = np.clip((x+16.)*.45,0.,1.)*np.clip((12.5-x)*.92,0.,1.)
    # 流線が濡れた舷側から一部だけ離れる位置に、厚みの違う泡の列を残す。
    eddy = .106*np.sin(x*1.743+v*2.17)+.069*np.sin(x*4.85-v*2.04)
    side = np.exp(-np.square((v-beam-.28-eddy)/.52))*s
    side *= .79+.23*np.sin(1.31*x-3.84*v)+.19*np.sin(2.92*x+2.17*v)
    lace = np.exp(-np.square((v-beam-.83+eddy)/.228))*s*(.57+.42*np.sin(x*.84+v*2.46))
    # 船尾材と舵の左右から流れが分かれ、合流点には一段高い波が残る。
    rudder = np.exp(-((x+14.27)/2.87)**2-((v-1.32-.19*after)/.88)**2)
    crest = .732*near+.41*apex+.39*bow+.253*wake+.178*side+.278*rudder+.042*lace
    # 船首が水を持ち上げる幅。手前への張り出しと風に削られる細かい波頭。
    pressure = np.exp(-np.square((x-10.21)/2.86)-np.square((v-beam-.53-eddy)/.426))
    lip = np.exp(-np.square((x-10.85)/1.47)-np.square((v-beam-.25+eddy)/.735))
    crest += .332*pressure+.199*lip
    stern = np.exp(-np.square((x+13.94)/3.32)-np.square((v-1.21)/2.52))
    chop = np.sin(3.46*x+1.83*v)*.071+.055*np.cos(8.11*v-2.57*x)+.057*np.cos(6.43*x+v*3.9)
    crest += (pressure+.58*near+.43*side+.672*stern)*chop
    foam = (.66*pressure+.761*lip+.491*near+.531*apex+.721*side+.341*lace+.79*np.maximum(0.,bow)+.389*rudder
            +.76*np.maximum(0.,wake)+.422*np.exp(-np.square((v-.63*np.sin(after*2.11))/(1.44+after*.147))-after*.03)*np.clip(after*.6,0.,1.))
    return crest,foam
