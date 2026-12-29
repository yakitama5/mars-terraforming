"""特定の露光を作る前に、機体、標識灯、5本の炎の合流点をピンホール投影で照合する。"""
import ast
import sys
from pathlib import Path
from math import radians,cos,sin,atan2,degrees
import numpy as np
import ascent

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'retake_v6/master'))
from timeline import dump,OUT

def from_source(path,field):
    module=ast.parse(path.read_text())
    return ast.literal_eval(next(n.value for n in module.body if isinstance(n,ast.Assign) and n.targets[0].id==field))

def spline(rows):
    data=np.asarray(rows,dtype=float)
    x,y=data[:,0],data[:,1:]
    h=np.diff(x)[:,None]
    m=np.diff(y,axis=0)/h
    rhs=np.zeros_like(y)
    M=np.eye(len(y))
    rhs[0]=m[0];rhs[-1]=m[-1]
    for j in range(1,len(y)-1):
        l,r=h[j-1,0],h[j,0]
        M[j,j-1:j+2]=r,2*(l+r),l
        rhs[j]=3*(r*m[j-1]+l*m[j])
    v=np.linalg.solve(M,rhs)
    def sample(t):
        i=max(0,min(len(y)-2,int(np.searchsorted(x,t))-1))
        u=(t-x[i])/h[i,0]
        return (1-u)**2*((1+2*u)*y[i]+u*h[i,0]*v[i])+u*u*((3-2*u)*y[i+1]+(u-1)*h[i,0]*v[i+1])
    return sample

def pose(curve,f):
    d,z,phi,lens,aim,stop,ev,lead=curve(f)
    h=ascent.height(f)
    rise=atan2(h+aim-z,d)
    base=radians(phi)
    az=radians(phi+lead)
    end=ascent.smooth(f,676,730)
    # 将来の向きは正確なQuaternionで別途計測する。ここでは評価用の仰角と見込み距離。
    t=ascent.smooth(f,716,739)
    lens+=t*(30-lens)
    az+=end*(radians(-266)-az)
    up=radians(90.45+(f-747)*.029)
    rise+=end*(up-rise)
    d*=1.-end
    z+=end*(1.45-z)
    centre=np.array([d*cos(base),d*sin(base),z])
    forward=np.array([-cos(az)*cos(rise),-sin(az)*cos(rise),sin(rise)])
    right=np.array([-sin(az),cos(az),0.])
    vertical=np.cross(right,forward)
    def project(p):
        r=p-centre
        return [640+1280*lens/36*(r@right)/(r@forward),360-1280*lens/36*(r@vertical)/(r@forward)]
    anchor=project(np.array([0.,0.,h]))
    joint=project(np.array([0.,0.,h-14.]))
    tip=project(np.array([0.,0.,h+110.54]))
    beacon=project(np.array([19.4,1.5,121.70]))
    return np.array([f,h,d,degrees(rise),lens,tip[1],anchor[1],joint[1],anchor[1]-tip[1],*beacon,*centre])

def trial(tag,track):
    curve=spline(track)
    a=np.array([pose(curve,f)for f in range(490,731)])
    d=np.diff(a[:,3])
    xyz=np.diff(a[:,-3:],axis=0)
    vel=np.linalg.norm(xyz,axis=1)*30
    report=dict(columns=['f','engine_z','range_m','tilt_deg','lens_mm','tip_v','nozzles_v','wake_v','ship_px',
                'beacon_u','beacon_v','x','y','z'],track=track,rows=a.tolist(),
                tilt_deg_per_frame=float(d.max()),speed_m_s=float(vel.max()),low_m_s=float(vel.min()))
    print(tag,'maximum tilt',round(d.max(),3),'maximum speed',round(vel.max(),1))
    for f in [505,540,597,636,656,675,689,700,710,723]:
        print(*np.round(a[f-490,:11],1).tolist())
    dump(OUT/f'scene05/framing/{tag}.json',report)

def tracking():
    before=from_source(OUT/'scene05/previewJet03/source/optics.py','TRACK')
    trial('original',before)
    after=[r for r in before if r[0]<526]+[
        (526,31.21,2.93,-250.53,22.27,3.56,7.1,-1.14,-2.75),
        (565,35.39,3.14,-252.44,23.58,6.83,7.,-1.16,-2.51),
        (612,43.78,3.55,-255.05,26.89,10.12,6.8,-1.11,-1.86),
        (656,49.09,3.4,-257.87,31.85,11.76,6.5,-1.08,-1.04),
        (685,46.87,3.13,-259.39,37.01,10.97,6.3,-1.12,-.81),
        (716,28.51,2.68,-263.5,38.74,7.01,5.84,-1.17,-.32),
        (732,6.01,2.46,-265.9,34.,1.14,4.13,-1.08,0.),
        before[-1]]
    trial('side',after)

if __name__=='__main__':tracking()
