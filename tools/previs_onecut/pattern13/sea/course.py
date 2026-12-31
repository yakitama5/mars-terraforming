"""左舷の外から檣を回り、甲板の観測者へ降りる飛行経路。"""
import math
from mathutils import Vector
from clock9 import ease


def moment(g):
    # 上陸直前の減速を長めに取る。帆・船・俳優・水面の時計は実時間のまま。
    return (g+6.31*ease(1348.,1384.,g)-8.71*ease(1375.,1427.,g)
            +2.4*ease(1427.,1455.,g))


def track(g, keys):
    for (a,x,dx),(b,y,dy) in zip(keys,keys[1:]):
        if g>b:
            continue
        u = (g-a)/(b-a)
        v = 1.-u
        return x*(1.-u*u*(3.-2.*u)) + y*u*u*(3.-2.*u) + (dx*v-dy*u)*u*v*(b-a)
    a,x,dx = keys[-1]
    return x + dx*(g-a)


def approach(g, orbit):
    def sample(n):
        eye,at,mm,focus,stop,shutter = orbit(n)
        axis = (at-eye).normalized()
        return (eye,math.degrees(math.atan2(axis.y,axis.x)),math.asin(axis.z),
                mm,focus,stop,shutter)
    now = sample(1368)
    last = sample(1367)
    def t(i, *keys):
        return track(g, [(1368,now[i],now[i]-last[i]),*keys])
    def key(f,pt,v):
        return f,Vector(pt),Vector(v)
    eye = t(0, key(1380,(-24.7,22.9,5.36),(.68,-.29,.06)),
        key(1395,(-12.2,17.9,6.78),(.935,-.35,.087)),
        key(1408,(-1.36,11.66,7.59),(.58,-.57,-.034)),
        key(1419,(.42,5.26,6.41),(-.22,-.41,-.13)),
        key(1431,(-2.4,1.12,5.56),(-.21,-.2,-.061)),
        key(1441,(-3.75,-.22,4.95),(-.057,-.065,-.038)),
        key(1464,(-4.29,-.9,4.61),(-.006,-.009,-.005)))
    a = math.radians(t(1,(1380,-36.,-.77),(1395,-60.,-2.55),(1408,-105.,-3.25),
                      (1419,-135.,-1.59),(1431,-146.,-.85),(1441,-157.,-1.1),(1464,-178.,-.25)))
    e = t(2,(1380,.166,.001),(1395,.076,-.012),(1408,-.121,-.013),
          (1419,-.246,-.004),(1431,-.206,.004),(1441,-.123,.009),(1464,.025,.002))
    aim = Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)))
    lens = t(3,(1380,18.35,-.055),(1398,17.5,.0),(1419,21.,.39),
             (1431,26.,.49),(1441,31.,.43),(1464,38.,.11))
    focus = t(4,(1380,31.,-.52),(1398,17.,-.73),(1419,9.,-.36),
              (1431,4.,-.34),(1441,2.12,-.05),(1464,1.42,-.008))
    stop = t(5,(1380,8.1,.0),(1430,6.8,-.06),(1464,5.65,0.))
    return eye,eye+aim,lens,focus,stop,.5
