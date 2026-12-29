"""放水口で決まる初速度と粒の半径。空中で受ける排炎の押しは飛行中だけ積分する。"""
import numpy as np
import hashlib
from scud import pulse,pattern
from wind_integral import drift
import deluge


def pressure(n):
    return pulse((n-163.)/28.)*(1.-.299*pulse((n-254.)/64.))*(1.-pulse((n-458.)/100.))


def drops(spray,w,f,*,contacts=True):
    n=f+97.
    age=np.mod(n/30.+w.epoch*w.period,w.period)
    born=n-30.*age
    flow=pressure(born)
    wind=pulse((born-241.)/18.)
    source=w.port[:,:3]+w.noise*.072
    initial=w.port[:,3:]*(1.+.134*np.sin(.45*born[:,None]))
    initial+=w.noise*(1.179+.486*wind[:,None])
    initial[:,2]*=.4+.6*flow
    p,v=spray.travel(source,initial,age)
    offset,speed=drift(born/30.,n/30.,241./30.,18./30.)
    accel=1.302*source[:,:2]
    p[:,:2]+=offset[:,None]*accel
    v[:,:2]+=speed[:,None]*accel
    # 発生量は出生時の圧力。粒の減衰と着地はその後の飛行に対応する。
    ease=spray.value_noise
    radius=w.size*flow*ease((born-163.)/11.)*ease(age*58.)
    radius*=ease((w.period-age)*14.)*ease((p[:,2]-.014)*12.)
    radius*=ease((np.linalg.norm(p[:,:2],axis=1)-6.96)*1.21)
    if contacts:radius=deluge.absorb('primary',f,age,radius)
    return p,v,radius,age


def splinters(spray,w,f,*,contacts=True):
    p0,v0,phase,r=w.scatter
    n=f+97.
    age=np.mod(n/30.+phase,1.)
    born=n-30.*age
    wind=pulse((born-241.)/18.)
    velocity,wet=pattern(p0,v0*(.84+.36*wind[:,None]),age,f)
    p,v=spray.travel(p0,velocity,age,1.61)
    # 地表からの二次飛沫は配管の放水より7コマ遅れる。
    ease=spray.value_noise
    width=r*pressure(born-7.)*ease(p[:,2]*13.)*ease((1.-age)*9.)*ease(age*64.)
    radius=width*wet
    if contacts:radius=deluge.absorb('secondary',f,age,radius)
    return p,v,radius,age


def frost(spray,w,f):
    n=f+97.
    if n>=316:return w.frag.show(f)
    source,initial,born,r=w.chips
    age=(n-born)/30.
    p,v=spray.travel(source,initial,np.maximum(0.,age),.347)
    ease=spray.value_noise
    radius=r*ease(age*8.)*ease(p[:,2]-.11)*ease((316.-n)/21.)
    radius*=ease((np.linalg.norm(p[:,:2],axis=1)-7.1)*2.)
    return w.frag.show(f,p,v,radius,1.53)


def sample(p,v,r,t):
    ids=np.flatnonzero(r>0)
    live=np.column_stack([ids,p[ids],v[ids],r[ids],t[ids]])
    assert np.isfinite(live).all()
    return dict(count=len(ids),sha256=hashlib.sha256(live.astype('<f4').tobytes()).hexdigest(),
                age_max=float(t[ids].max(initial=0.)),radius_max=float(r[ids].max(initial=0.)))
