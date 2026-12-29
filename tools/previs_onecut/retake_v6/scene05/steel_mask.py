"""飛び出す粒は自分の吐出口・床を離れた露光から有効にする。"""
from functools import lru_cache
import numpy as np

@lru_cache(None)
def emergence(kind):
    from deluge import TABLE
    with np.load(TABLE) as d:
        if kind+'_gate' not in d:return None
        rows=d[kind+'_gate']
    return np.r_[rows[:,0]*1024.+rows[:,1],np.inf],np.r_[rows[:,2],-np.inf]

def gate(kind,f,age,width):
    data=emergence(kind)
    if data is None:return width
    keys,opening=data
    index=np.arange(len(age))*1024.+f-30*age
    i=np.searchsorted(keys,index-1.e-6)
    # 生まれる前まで露光を延長すると、噴出口や床の裏から粒が出てしまう。
    blocked=(30.*age<=.25)|((abs(keys[i]-index)<1.e-6)&(f-.25<=opening[i]))
    return np.where(blocked,0.,width)
