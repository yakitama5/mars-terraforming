"""読み取り。親指と中指・薬指・小指を縁に掛けたまま、示指の腹を刻みへ送る。単位 mm。"""
from math import cos, sin, sqrt
import numpy as np
from mathutils import Vector
import stage as s
from clock9 import ease
from bench.support import distance,unit,weight

ANGLE=.139
DIVISIONS=6


def clock(g):
    # 針先まで来た指に九コマ分、息を置く。船の揺れと瞬きは止めない。
    from clock9 import smooth
    return g-9.*(smooth(1546.,1563.,g)-smooth(1575.,1597.,g))


def reach(g):
    g=clock(g)
    return ease(1526.,1543.,g)-ease(1557.,1574.,g)


def locate(a,b,p,r,t):
    """半径r,tの交円上で元の折れる向きに最も近い点。"""
    d=np.linalg.norm(b-a)
    axis=(b-a)/d
    along=(d*d+r*r-t*t)/(2.*d)
    radial=(p-a)-axis*((p-a)@axis)
    return a+along*axis+sqrt(r*r-along*along)*unit(radial)


def index_pose(chain,f):
    tip,distal,middle,base=chain
    a=-ANGLE*f
    u,v,z=tip
    mark=np.array([cos(a)*u-sin(a)*v,sin(a)*u+cos(a)*v,z-.042*f])
    # 基節から末節へ。各節の長さを保ち、指の付け根と指腹の両端を拘束する。
    l0,l1,l2=np.linalg.norm(np.diff(chain,axis=0),axis=1)
    chord=np.linalg.norm(middle-tip)
    wide=chord+(l0+l1-chord)*.865*f
    m=locate(base,mark,middle,l2,wide)
    d=locate(m,mark,distal,l1,l0)
    return np.stack([mark,d,m,base])


def tip(g,chain):
    # 末節の撮影票にも形状キーと同じ線形補間を使う。
    f=reach(g)*DIVISIONS
    i=min(DIVISIONS-1,int(f))
    buf=np.asarray(chain)[:,:3]
    a=index_pose(buf,i/DIVISIONS)[0]
    b=index_pose(buf,(i+1)/DIVISIONS)[0]
    return Vector((a+(b-a)*(f-i))*.001)


def weights(xyz,bones,palm):
    name="index"
    own=distance(xyz,[bones[name]])
    other=distance(xyz,[v for k,v in bones.items() if k!=name]+list(palm))
    chain=np.array(bones[name])[:,:3]
    ends=np.diff(chain,axis=0)
    start=(chain[3]-xyz)@unit(ends[2])
    ramp=weight((start-12.1)/14.69)
    width=1.76+17.37*weight((26.-start)/9.4)
    mask=ramp*weight((other-own)/width)
    a=weight(((xyz-chain[1])@unit(unit(ends[0])+unit(ends[1])))/12.91)
    b=weight(((xyz-chain[2])@unit(unit(ends[1])+unit(ends[2])))/13.41)
    return np.column_stack(((1.-a)*(1.-b),a*(1.-b),b))*mask[:,None]


def shift(xyz,chain,w,f):
    dest=index_pose(chain,f)
    out=np.zeros_like(xyz)
    for i in range(3):
        r=Vector(chain[i+1]-chain[i]).rotation_difference(Vector(dest[i+1]-dest[i]))
        delta=(xyz-chain[i+1])@np.asarray(r.to_matrix()).T+dest[i+1]-xyz
        out+=w[:,i,None]*delta
    return out


def fit(hand,bones,palm):
    """手根のキーを残し、外周へ滑らせる指の三節と爪にだけ変形を加える。"""
    chain=np.array(bones['index'])[:,:3]
    nail,=[p for p in hand.parent.children if p.name.startswith('index • nail')]
    for part in (hand,nail):
        v=np.empty((len(part.data.vertices),3),'f')
        part.data.vertices.foreach_get('co',v.ravel())
        xyz=v.astype(float)*1000.
        if not part.data.shape_keys:
            part.shape_key_add(name='Pinch')
        w=weights(xyz,bones,palm) if part==hand else np.tile([1.,0.,0.],(len(v),1))
        keep=np.flatnonzero(w.sum(axis=1)>0.)
        for i in range(1,DIVISIONS+1):
            key=part.shape_key_add(name=f'Read scale {i}',from_mix=False)
            p=xyz.copy()
            p[keep]+=shift(xyz[keep],chain,w[keep],i/DIVISIONS)
            key.data.foreach_set('co',np.ascontiguousarray(p*.001,'f').ravel())
            for g in range(1525,1598):
                key.value=max(.0,1.-abs(reach(g)*DIVISIONS-i))
                s.key(key,g,'value')
