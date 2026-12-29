"""支持腕への吸収時刻を粒の番号・放出時刻で引く。再開時、逆順、同じ番号の次周期も独立。"""
from functools import lru_cache
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene05'
ARMS=ROOT/'deluge01'/'contacts.npz'
TABLE=ROOT/'steel01'/'contacts.npz'


@lru_cache(None)
def events(kind):
    with np.load(TABLE) as data:
        rows=data[kind]
    # 各粒の最短周期は20コマ以上。時刻の丸めで異なる周期が混ざらない。
    keys=rows[:,0]*1024.+rows[:,1]
    assert np.all(np.diff(keys)>0)
    return np.r_[keys,np.inf],np.r_[rows[:,2],np.inf]


def contact(kind,f,age,width):
    # 露光末端までに濡れた鋼に当たる粒はその露光から除く。位置・速度・粒の時計は変えない。
    keys,when=events(kind)
    key=np.arange(len(age))*1024.+(f-30.*age)
    i=np.searchsorted(keys,key-1.e-6)
    kill=(abs(keys[i]-key)<1.e-6)&(when[i]<=f+.25)
    return np.where(kill,0.,width)


def absorb(kind,f,age,width):
    if TABLE.parent.name.startswith('deluge'):
        return contact(kind,f,age,width)
    from steel_mask import gate
    return gate(kind,f,age,contact(kind,f,age,width))
