"""初動の拘束を変えた場合に、ノズルが塔頂に届く時刻の差を測る。"""
from timeline import *
from rk_reach import reach
from gates import book
from math import ceil

def calculate():
    f0=ascent.RELEASE
    survey=OUT/'scene05/survey01/bounds.json'
    feature=max(read(survey),key=lambda r:r['hi'][2])
    assert feature['name']=='S04_LUT_Beacon'
    height=feature['hi'][2]
    ref=ascent.solve(height)
    y=ascent.height(f0+.69*FPS)
    table={}
    for key,z in (('unrestrained',None),('model',y),('six_inch',.1524)):
        solution=[]
        for dt in (1./2000,1./4000):
            a=reach(ascent.THRUST,ascent.WEIGHT,ascent.BURN,ascent.G,height,stop=z,dt=dt)
            solution.append(a)
        coarse,fine=solution
        error=abs(coarse['reach_time']-fine['reach_time'])
        assert error<1.e-8
        fine.update(first_frame=ceil(f0+fine['reach_time']*FPS),clock=f0+fine['reach_time']*FPS,
              delta_fps30=(fine['reach_time']-ref['seconds'])*FPS,halving_error_s=error)
        table[key]=fine
    assert abs(table['model']['delta_fps30'])<1.e-5
    assert table['model']['first_frame']==table['six_inch']['first_frame']==689
    assert table['unrestrained']['first_frame']<689
    observations=[]
    for f in (345.,348.75,355.,360.,365.7,367.4418716662,375.,405.,435.):
        z,v,a=ascent.state(f)
        t=(f-f0)/FPS
        m=ascent.WEIGHT-ascent.BURN*t
        force=ascent.THRUST-(ascent.G+a)*m
        assert force>=-1.e-6
        observations.append(dict(f=f,seconds=t,height_m=z,velocity_m_s=v,net_m_s2=a,mass_kg=m,
                                 equivalent_resistance_N=max(0.,force)))
    return dict(reference=ref,tests=table,readings=observations,survey=sha(survey),
                step_s=1./ascent.HZ,integrator=sha(HERE/'rk_reach.py'),
                model=sha(SRC/'scene05/ascent.py'),measured_rod_force=False)

if __name__=='__main__':
    data=calculate()
    dump(book('C',1)/'resistance.json',data)
    print([(k,v['reach_time'],v['delta_fps30'])for k,v in data['tests'].items()])
