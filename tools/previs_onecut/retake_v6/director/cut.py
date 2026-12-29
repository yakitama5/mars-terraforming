"""監督再試写のタイムシート。f は各章1始まり。時計を詰めるのは発射の構えだけ。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'master'))
import timeline as stock
from ignition26 import trackclock
from itertools import accumulate
from ascent import RELEASE,END,FULL,ZERO,state,smooth

from ignition26.countdown import *
LENGTHS=(*stock.AFTER[:4],END-SHIFT,*stock.AFTER[5:])
BOUNDARIES=tuple(accumulate((0,*LENGTHS)))
N=BOUNDARIES[-1]
assert (HIGH,ARMED,LAUNCH,LENGTHS[4],N)==(144,192,201,603,3456)

def frame(s,f):
    assert 1<=s<=7 and 1<=f<=LENGTHS[s-1] and int(f)==f
    return BOUNDARIES[s-1]+f

def project(g):
    """旧比較写真の撮影時刻に一番近い画角の上映位置。点火の同時刻比較は別指定。"""
    if g<=stock.HEAD[4]:return g
    if g>stock.HEAD[5]:return g-SHIFT
    return stock.HEAD[4]+int(round(trackclock.reel(g-stock.HEAD[4])))

def reel():
    for s,n in enumerate(LENGTHS,1):
        for a in range(1,n+1):
            g=frame(s,a)
            yield dict(scene=s,frame=a,G=g,k=g-1,pts=(g-1)*512,sample=(g-1)*1600)

def schedule():
    timetable=[]
    for i in range(8,8*LENGTHS[4]+1):
        a=i/8
        f=physical(a)
        y,v,acc=state(f)
        timetable.append([a,camera(a),f,stock.HEAD[4]+a,thrust(a),y,v,acc])
    return dict(rate=30,lengths=LENGTHS,N=N,head=BOUNDARIES,original=stock.HEAD,
        deluge=WATER,ignition=[IGNITION+x for x in STAGGER],full=HIGH,range_zero=ARMED,
        release=LAUNCH,umbilical=LAUNCH+10,fade=[LENGTHS[4]-44,LENGTHS[4]],
        origin=stock.sha(Path(__file__)),track=stock.sha(Path(trackclock.__file__)),
        legend=['F','camera','physical','G','chamber','height','velocity','a'],
        samples=timetable)

if __name__=='__main__':
    trackclock.test()
    rows=schedule()
    assert [r['G']for r in reel()]==list(range(1,N+1))
    assert [project(t)for t in stock.HEAD]==list(BOUNDARIES)
    assert thrust(IGNITION)==0 and thrust(HIGH)==1
    assert state(physical(LAUNCH))[0]==0
    stock.dump(stock.OUT/'director/times.json',rows)
    for key in ('deluge','ignition','full','range_zero','release','umbilical','fade'):
        a=rows[key]
        print(key,a,[(frame(5,n)-1)/30 for n in (a if type(a)==list else[a])])
