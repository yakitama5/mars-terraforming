"""バルブが開く時刻を上映時刻で表す。機体・押え金物・吊り金具は同じ実時間だけ進める。"""
from ascent import RELEASE,END,FULL,ZERO,smooth
from ignition26 import trackclock
SHIFT=trackclock.SHIFT
IGNITION=75
STAGGER=(0,6,6,12,12)
WATER=51
LAUNCH=RELEASE-SHIFT
HIGH=FULL-SHIFT
ARMED=ZERO-SHIFT

def pressure(a,i):
    d=STAGGER[i]
    return smooth(a,IGNITION+d,HIGH-12+d)

def thrust(a):
    return sum(pressure(a,i) for i in range(5))*.2

def physical(a):
    return a+SHIFT

def camera(a):
    return trackclock.track(a)
