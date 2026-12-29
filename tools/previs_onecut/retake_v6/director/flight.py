"""新版の点火・退避・離床と塔頂通過を、採用原画の評価済み行列・音の時計と照合。"""
from show import *
from director.launch import FIRST_NEW,LIMIT
import csv
from math import degrees,acos
from ignition26 import trackclock
from plume27 import shutter

def evaluate(a,row,fresh):
    f=cut.physical(a)
    stamp=cut.frame(5,a)
    if a<=50:
        assert row['frame']==a
    else:
        assert row['frame']==f
    h,v,acc=cut.state(f)
    if a<=16:
        assert h==0. and row['camera']['frame']==a
    else:assert abs(row['sim'][0]-h)<.0001
    if 'evaluated'in row.get('vfx',{}):
        assert np.max(abs(np.subtract(row['vfx']['evaluated'],[0.,0.,h])))<.0001
    pressure=cut.thrust(a)
    if fresh:
        current=row['screening']
        assert current['G']==stamp and current['frame']==a
        assert current['projected']==cut.camera(a)
        assert abs(pressure-row['vfx']['thrust'])<1e-6
        assert abs(current['pressure']['pressure']-pressure)<1.e-6
        assert all(k>=0. for k in current['pressure']['flux'])
        if a<=75:assert max(current['pressure']['flux'])<.0001
    if a>cut.LAUNCH:assert v>0 and h>0 and acc>0
    else:assert v==h==0.
    y,v2,_=ascent.state(f,4800)
    assert max(abs(y-h),abs(v2-v))<.00001
    return dict(G=stamp,F=a,seconds=(stamp-1)/30,camera_F=cut.camera(a),camera_speed=trackclock.speed(a),
                physical_F=f,initial_sample=(stamp-1)*1600,chamber=pressure,
                kg=ascent.WEIGHT-ascent.BURN*max(0.,(a-cut.LAUNCH)/30),m=h,m_s=v,m_s2=acc,convergence_m=abs(y-h))

def summary():
    rail=read(OUT/'scene05/masterV6_01/qa/rail.json')
    survey=float(rail['surveyed_beacon'][2])
    top=ascent.solve(survey)
    spec=read(HOME/'times.json')
    twr=ascent.THRUST/(ascent.G*ascent.WEIGHT)
    assert 1.15<twr<1.20 and 1.5<(twr-1)*ascent.G<2.
    assert max(abs(cut.physical(t[0])-t[2]) for t in spec['samples'])==0
    a=top['clock_F']-cut.SHIFT
    assert 544<a<545
    assert spec['release']==201 and spec['ignition'][0]==75
    return dict(survey=survey,meters=top['height_m'],clear_F=a,clear_G=a+HEAD[4],elapsed=top['seconds'],
                clear_seconds=(a+HEAD[4]-1)/30,thrust_N=ascent.THRUST,kg=ascent.WEIGHT,kg_s=ascent.BURN,
                gravity=ascent.G,twr=twr,free_acceleration=(twr-1)*ascent.G,
                pad_motion=[dict(time=t,state=ascent.state(cut.physical(cut.LAUNCH)+30*t))for t in (0,.33,.69,1,2,5,10)])

def full(version):
    folder=HOME/version
    light=read(folder/'light.json')
    assert light['mode']=='full' and light['clock']==sha(HOME/'times.json')
    frames={r['screen_frame']:r for r in light['captures']}
    assert sorted(frames)==list(range(FIRST_NEW,LIMIT+1))
    positions=[]
    last_c=None
    for a in range(1,604):
        i=cut.frame(5,a)
        orig=i+cut.SHIFT if a>50 else i
        r=frames.get(a)
        if r:
            path=BASE/r['negative']
            assert r['screen_G']==i and r['G']==orig and r['exposure']['receipt']==sha(path.with_suffix('.json'))
        else:
            p=read(FIRST/f'log/{orig:04}.json')
            path=BASE/p['input']
            if not p['rendered']:
                assert a<=16 and p['input_hash']==sha(path)
                path=BASE/p['original']
                assert sha(path)==p['receipt']
            else:assert sha(path.with_suffix('.json'))==p['receipt']
        entry=read(path.with_suffix('.json'))
        assert entry['sha256']==sha(path)
        measures=evaluate(a,entry,'screening'in entry)
        camera=np.array(entry['camera']['camera_world'])
        if last_c is not None:
            measures['pan_deg']=degrees(acos(float(np.clip(last_c[:3,2]@camera[:3,2],-1.,1.))))
            measures['translation_m']=np.linalg.norm(camera[:3,3]-last_c[:3,3])
        last_c=camera
        if r and r.get('transport'):
            sim=r['transport']
            assert sim['samples']==shutter.count(a)
            for key in ('samples','opacity','peak_jet','rays','peak_refraction','clipped','positive'):
                measures[key]=sim[key]
        positions.append(measures)
    assert all(b['m']>a['m']for a,b in zip(positions[200:],positions[201:]))
    assert len({p['initial_sample']for p in positions})==603
    text=folder/'flight.csv'
    with text.open('w',encoding='utf-8')as f:
        writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in positions for k in r)))
        writer.writeheader()
        writer.writerows(positions)
    q=summary()
    report=dict(**q,camera_peak=max(k['pan_deg']for k in positions[1:]),
                max_convergence=max(k['convergence_m']for k in positions),points=len(positions),
                exposures=sha(folder/'light.json'),time=sha(HOME/'times.json'),data=sha(text))
    dump(folder/'flight.json',report)
    print(report['points'],report['clear_seconds'],report['camera_peak'],report['max_convergence'])

if __name__=='__main__':
    if len(sys.argv)==1:print(summary())
    else:full(sys.argv[1])
