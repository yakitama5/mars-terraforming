"""6番の着水で泡群を分裂させる。入射側と床の反応は I21d を継承。"""
from functools import lru_cache
from pathlib import Path
import numpy as np
from spray21 import flow, clearance
from torrent39 import jet as parent

OUT = Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/spindrift52'
START, END = parent.START, parent.END


@lru_cache(None)
def fragments():
    # 着水時の泡の広がりで分割数を決め、同じ周期の途中では変えない。
    source = parent.supply()
    radius = (.020+.033*source['size']**1.47)*(1.-.46*source['lift']**2)
    n = np.maximum(1, np.rint((radius/.014)**2).astype(int))
    ids = np.repeat(np.arange(parent.COUNT), n)
    rank = np.arange(len(ids)) - (np.cumsum(n)-n)[ids]
    rng = np.random.default_rng(5217)
    def noise():
        return rng.random(len(ids))
    theta = source['angle'][ids]+(rank+.72*noise())*2*np.pi/n[ids]
    scatter = (.28+.72*noise())*(n[ids]>1)
    kick = np.column_stack((np.cos(theta), np.sin(theta), .23*(2*noise()-1)))
    kick *= (.24*scatter)[:,None]
    stretch = 1.+(.34*noise()-.08)*(n[ids]>1)
    weight = .55+.45*noise()
    share = weight / np.sqrt(np.bincount(ids, weights=weight**2*stretch)[ids])
    return ids, rank, kick, stretch, share


COUNT = len(fragments()[0])


def drops(f):
    base = parent.drops(f)
    ids, rank, kick, stretch, share = fragments()
    d = {k:a[ids] for k,a in base.items()}
    hit = d['hit']
    d['r'][~hit & (rank>0)] = 0.
    dt = d['age'][hit]-d['time'][hit]
    bounce = d['rebound'][hit]
    # 反発に衝突速度比例の横散乱を与え、入射の鉛直速度の反転量で上限を決める。
    speed = -d['impact'][hit]
    v = bounce+kick[hit]*speed[:,None]
    limit = np.maximum(np.linalg.norm(bounce,axis=1), .78*speed)
    v *= np.minimum(1.,limit/np.linalg.norm(v,axis=1))[:,None]
    d['rebound'][hit] = v
    drag = 1.92
    t = -np.expm1(-drag*dt)/drag
    d['p'][hit] = d['landing_point'][hit]+v*t[:,None]
    d['p'][hit,2] -= flow.G*(dt-t)/drag
    d['v'][hit] = v*np.exp(-drag*dt[:,None])
    d['v'][hit,2] -= flow.G*t
    d['ratio'][hit] *= stretch[hit]
    d['r'][hit] *= share[hit]
    # 露光の端で床を抜ける前に泡を吸収する。
    gap = d['p'][hit,2]-abs(d['v'][hit,2])/120.-d['r'][hit]*d['ratio'][hit]
    d['r'][hit] *= flow.smooth((gap-.003)/.013)
    return d


@lru_cache(None)
def table():
    with np.load(OUT/'mask.npz') as data:
        return dict(data)


def sample(f):
    d = drops(f)
    key = clearance.signature(d)
    t = table()
    assert t['signatures'][f-START] == key, f
    d['r'] *= np.unpackbits(t['visible'][f-START],count=COUNT)
    return d,key
