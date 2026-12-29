"""通信操作の間に地球が旗竿をかすめるのを避ける。F166と266で元の実軌道の接線を共有。"""
import numpy as np
import ground
import orbit
from base06 import sha, read

START,END=166,266


def refined():
    base=orbit.TRACK
    rows=np.c_[base.x,base.y].copy()
    assert tuple(rows[[4,9],0])==(START,END)
    # 方位の戻りを手前へ。操作直前に着陸船が飛行士の後ろを通り終える。
    rows[5:9,1]=[22.8,2.68,1.42,-.29]
    rows[8,3]=.008
    rows[6,5]-=.044
    rows[7,5]-=.034
    rows[6:8,6]-=.54
    return orbit.Curve(rows,{START:base.v[4],END:base.v[9]})


def install():
    old=orbit.TRACK
    new=refined()
    for t in np.arange(-130,3011)/8:
        if t<=START or t>=END:assert np.array_equal(old(t),new(t))
    orbit.TRACK=new


def unchanged(f):
    return f<START or f>END


if __name__=='__main__':
    install()
    print('VERIFIED',orbit.measure()['sweep_deg'])
