"""磨き皿の上でレンズの縁に左中指を添える。指先と爪床を同じ三節で動かす。"""
from math import sin

import numpy as np
from mathutils import Quaternion, Vector

import stage as s
from clock9 import ease
from bench.lens_grip import PINCH, PALM

# 末節から基節までの長さをつまみ姿勢と揃え、屈曲を同一平面に置く。単位は mm。
PRESS=np.array(((32.77,3.93,21.79),(35.12,11.95,44.13),
                (53.69,32.36,59.27),(76.67,45.50,32.57)))
BASE=np.asarray(PINCH['middle'])[:,:3]
BONES=np.diff(BASE,axis=0)
# 最後に指の付け根で半度内旋させ、指腹を約0.1 mm沈める。
PRESS=(PRESS-BASE[-1])@np.asarray(Quaternion((0.,0.,1.),.01187).to_matrix()).T+BASE[-1]


def duty(g):
    # 置いた後に荷重を移し、布を離すより一足早く中指の力を抜く。
    hold=ease(1876.,1904.,g)-ease(1945.,1961.,g)
    return hold*(.9972+.0028*sin(.311*(g-1905.)))


def unit(a):
    return a/np.linalg.norm(a)


def weight(a):
    x=np.clip(.5+.5*a,.0,1.)
    return x*x*(3.-2.*x)


def distance(xyz,bones):
    result=np.full(len(xyz),np.inf)
    for line in bones:
        for a,b in zip(line,line[1:]):
            ray=np.subtract(b[:3],a[:3])
            start=xyz-np.asarray(a[:3])
            d=np.clip((start@ray)/(ray@ray),0.,1.)
            radius=a[3]+(b[3]-a[3])*d
            gap=np.linalg.norm(start-d[:,None]*ray,axis=1)-radius
            result=np.minimum(result,gap)
    return result


def weights(xyz):
    own=distance(xyz,[PINCH['middle']])
    other=distance(xyz,[v for k,v in PINCH.items() if k!='middle']+list(PALM))
    # 股の根元を掌になじませ、隣の指には追従させない。
    # 指の付け根の変形は広い範囲に分け、指先で人差し指と隣り合う部分では
    # 境界を両指の空隙より狭くする。爪は末節と同じ角度で回す。
    fade=weight(((BASE[3]-xyz)@unit(BONES[-1])-7.3)/16.65)
    radius=np.linalg.norm(xyz-BASE[3],axis=1)
    width=2.46+5.04*weight((26.-radius)/8.)
    mask=weight((other-own)/width)*fade
    a=weight(((xyz-BASE[1])@unit(unit(BONES[0])+unit(BONES[1])))/8.48)
    b=weight(((xyz-BASE[2])@unit(unit(BONES[1])+unit(BONES[2])))/9.62)
    return np.column_stack(((1.-a)*(1.-b),a*(1.-b),b))*mask[:,None]


def pose(xyz,w,value):
    anchor=BASE[-1]
    result=xyz.copy()
    for i in (2,1,0):
        old=BASE[i+1]
        rotation=Vector(BONES[i]).rotation_difference(Vector(PRESS[i+1]-PRESS[i]))
        matrix=np.asarray(Quaternion().slerp(rotation,value).to_matrix())
        delta=(xyz-old)@matrix.T+anchor-xyz
        result+=w[:,i,None]*delta
        anchor=anchor-matrix@BONES[i]
    return result


def fit(skin):
    nail,=[p for p in skin.parent.children if p.name.startswith('middle • nail')]
    for name,part in (('skin',skin),('nail',nail)):
        v=np.empty((len(part.data.vertices),3),'f')
        part.data.vertices.foreach_get('co',v.ravel())
        xyz=1000.*v.astype(float)
        w=weights(xyz)
        part.shape_key_add(name="Pinch")
        for i in range(1,5):
            key=part.shape_key_add(name="Settle %s %d"%(name,i),from_mix=False)
            p=pose(xyz,w,i*.25)*.001
            key.data.foreach_set('co',np.ascontiguousarray(p,'f').ravel())
            for g in range(1875,1963):
                key.value=max(.0,1.-abs(duty(g)*4.-i))
                s.key(key,g,'value')


def keratin(skin):
    """左手の爪の生え際と白い縁。指先と一緒に傾く小さな照りを返す。"""
    nail,=[p for p in skin.parent.children if p.name.startswith('index • nail')]
    m=nail.data.materials[0]
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    colour=bs.inputs['Base Color'].links[0].from_socket
    rough=bs.inputs['Roughness'].links[0].from_socket
    s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',colour,(1.256,1.463,1.584)))
    s.feed(m,bs,'Roughness',s.mathnode(m,'MULTIPLY',rough,.804))
    s.feed(m,bs,'Coat Weight',.366)
    s.feed(m,bs,'Coat Roughness',.278)
