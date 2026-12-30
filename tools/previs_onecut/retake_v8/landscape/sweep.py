"""走路の縁の丈の異なる穂。植物は地面に固定し、動くのは上端と撮影機だけ。"""
import ctypes as ct
from functools import lru_cache

import numpy as np

from plain import ease, project, vec
import plates as p


@lru_cache(maxsize=1)
def engine():
    lib = p.library('sweep.cpp')
    fp = np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS')
    return p.function(lib, 'stalks', ct.c_int, ct.c_int, ct.c_int, fp, fp, fp)


def heights(roots):
    # v4.s02_terrain.height のうち、半径43m以内にある走路に寄与する2成分。
    theta = np.radians(40.5)
    x = roots[:,0]*np.cos(theta)-roots[:,1]*np.sin(theta)
    y = roots[:,0]*np.sin(theta)+roots[:,1]*np.cos(theta)
    radius = np.hypot(x, y*.78)
    assert np.max(radius)<43.
    flats = .038*np.sin(x*.33+y*.21)+.031*np.cos(y*.48-x*.19)
    swales = .98*np.sin(x*.064+y*.054+.75*np.sin(y*.018))+.76*np.cos(y*.088-x*.048)
    return -24.+flats+swales*ease(13.,57.,radius)


@lru_cache(maxsize=1)
def layout():
    # 踏み跡より右手。進行を基準に距離、横位置、平均の丈、葉の数を指定。
    plan = [(-.7, 3.23, .41, 38), (.56, 3.02, .34, 26), (1.88, 3.3, .49, 47),
            (2.36, 3.22, .32, 14), (6.73, 3.18, .46, 43), (7.14, 3.01, .37, 31),
            (8.75, 3.49, .47, 31), (11.86, 3.29, .54, 38), (12.11, 3.58, .39, 23),
            (17.32, 3.01, .44, 38), (19.74, 3.21, .53, 49), (20.15, 3.48, .38, 22)]
    rng = np.random.default_rng(87432)
    rows = []
    for along, cross, height, n in plan:
        offset = rng.normal([along,cross],[.127,.13],(n,2))
        assert min(offset[:,1])>2.55
        root = offset@np.array([[.165,.986,0.],[.986,-.165,0.]])/np.hypot(.165,.986)
        root[:,2] = heights(root)-.026
        phi = rng.uniform(0., 2.*np.pi, n)
        seed = rng.random(n)<.18
        height = height*rng.uniform(.53,1.16,n)*(1.+.21*seed)
        width = rng.uniform(.0024,.0083,n)
        key = rng.uniform(.62,1.32,n)*rng.uniform(.71,1.18)
        spread = (.23+.42*rng.random(n))*(1.-.45*seed)
        for j in range(n):
            joints = []
            support = [0., .17, .34, .5, .64, .76, .84, .9, .94, .978, 1.]
            for u in support:
                # 茎は弧を描いて傾く。先端は軽く、強い風では穂首が遅れて動く。
                bend = u*u*spread[j]
                tip = root[j]+height[j]*np.array([bend*np.sin(phi[j])-.085*u*u,
                    bend*np.cos(phi[j])+.084*u, u-.33*bend*bend])
                joints.append(tip)
            for i,(a,b) in enumerate(zip(joints,joints[1:])):
                lower, upper = support[i:i+2]
                u = .5*(lower+upper)
                head = float(np.exp(-((u-.907)/.058)**2)) if seed[j] else 0.
                width_m = width[j]*(1.-.8*u)+.006*head
                hue = vec(43.,76.,103.)*key[j]*(.52+.63*u)
                hue += head*vec(3.,9.,14.)
                rows.append([*a,*b,lower,upper,phi[j],width_m,*hue])
    return np.array(rows)


def animate(t, row):
    a, b = row[:,:3].copy(), row[:,3:6].copy()
    for point, u in [(a,row[:,6]),(b,row[:,7])]:
        angle = (1.86*t-.72*point[:,0]+1.28*point[:,1]+.17*row[:,8]-.64*u)
        point[:,0] += (.022*np.sin(angle)+.009*np.sin(2.23*angle+.81))*u*u
        point[:,1] += .013*np.cos(angle*.73)*u*u
        point[:,2] += .004*np.sin(angle-.5)*u*u
    return a,b


def stems(t, ratio=1.):
    g = t.g
    time = (t.stage-560.)/30.
    mesh = layout()
    a,b = animate(time,mesh)
    x0,y0,d0 = project(a,g)
    x1,y1,d1 = project(b,g)
    keep = ((np.minimum(d0,d1)>.32)&(np.maximum(d0,d1)<7.)&
            (np.minimum(x0,x1)<p.W+160.)&(np.maximum(x0,x1)>-160.)&
            (np.minimum(y0,y1)<p.H+160.))
    out = np.zeros((p.H,p.W,4), 'f')
    if not keep.any():
        return out[...,:3], dict(stems=0, film=0.)
    d = .5*(d0[keep]+d1[keep])
    a,b = animate(time-1./30.,mesh[keep])
    prev_x,prev_y,_ = project((a+b)*.5,g-1)
    a,b = animate(time+1./30.,mesh[keep])
    next_x,next_y,_ = project((a+b)*.5,g+1)
    vx,vy = (next_x-prev_x)*.25,(next_y-prev_y)*.25
    w = mesh[keep,9]*t.focal/d
    sigma = np.sqrt((t.coc(d)*.67)**2+(.72*w)**2+2.35)
    amp = ease(7.,3.5,d)*ease(.32,.67,d)*np.minimum(1.7,w/sigma)
    # 粗い広角移動の端は木立を避け、手前にピントが寄る瞬間に見せる。
    amp *= ease(939.,950.,g)*(1.-ease(1048.,1062.,g))
    rows = np.column_stack((x0[keep],y0[keep],x1[keep],y1[keep],vx,vy,d0[keep],d1[keep],
                            sigma,amp,mesh[keep,10:13])).astype('f')
    assert rows.shape[1]==13 and np.isfinite(rows).all()
    engine()(p.W,p.H,len(rows),rows,t.d,out)
    opacity = 1.-np.exp(-out[...,3]*ratio)
    chroma = out[...,:3]/np.maximum(.001,out[...,3:])
    return (chroma-t.bgr)*opacity[...,None], dict(stems=len(rows), film=float(opacity.mean()),
            fastest=float(np.max(np.hypot(vx,vy))), near_m=float(np.min(d)))
