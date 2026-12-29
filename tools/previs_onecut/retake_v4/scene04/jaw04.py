"""紙の上の二指支持から三点支持まで。指の座標はmm、骨は角度単位。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from weights04 import *
def scipy():
    cache=Path.home()/'.cache/uv/archive-v0/WGH12TvXmDzwIO7x'
    sys.path.append(str(cache))
    from scipy.optimize import least_squares
    return least_squares
def clamp(a,l,r):return min(max(a,l),r)
def numrotate(r):return numeric(rot(*r).to_matrix())
def degrees2(a):return np.array([cos(radians(a)),sin(radians(a))])
def section(tip):
    theta=math.atan2(*tip[:,:2].mean(axis=0)[::-1])
    d=np.arange(-90,91,3)*pi/180+theta
    xy=np.array([np.cos(d),np.sin(d)])
    return np.max((tip[:,:2]@xy).min(axis=0)-4.5*np.cos((d+pi/6)%(pi/3)-pi/6))
def axis_point(tip):
    # 円柱の軸から指腹へ最短の問い合わせ。軸に沿って探索
    r=np.sum(tip[:,:2]**2,axis=1)
    ix=np.argmin(r)
    return tip[ix]
def tangents(deg):
    a=np.radians(deg)
    return np.array([np.cos(a),np.sin(a)])
class Contact:
    def __init__(self,p):
        self.p=p
        self.m=m=Map(np.load(HAND/'stencil.npz'),'R')
        self.index=[np.where(np.isin(m.idx,p.regions['R_'+d+'3'].vertices))[0] for d in NAMES]
        self.sizes=[len(x)for x in self.index]
        self.small=np.concatenate(self.index)
        self.regions=[p.regions['R_'+d+'3']for d in NAMES]
        self.mat=m.matrix[self.small]
        self.faces=[np.array(r.faces)for r in self.regions]
        self.W=tripod(p)
        self.P=pickup(p)
        self.P[0,0,2]=11.
        self.P[1,0,0]=39.
        self.P[1,0,2]=-1.2
        self.prev=None
    def relative(self,t):
        q0=tool_axes(0,0).inverted()@axes('R',4,0,0)
        q1=self.p.part.to_quaternion()
        q=turn(q0,q1,t)
        a=(1.-t)*self.P+t*self.W
        y=numeric(self.p.part.translation)*1000
        off=(1.-t)*np.array([16.,92.,198.])+y*t
        return q,a,off
    def pos(self,q,a,off):
        aux=self.m.solve(a)
        x=self.mat@aux[:,:3].transpose(0,2,1).reshape((-1,3))
        return np.split((1000*x)@numeric(q.to_matrix()).T+off,np.cumsum(self.sizes)[:-1])
    def inspect(self,q,a,off):
        points=self.pos(q,a,off)
        for i,d in enumerate(NAMES):
            b=BVHTree.FromPolygons((points[i]/1000).tolist(),self.regions[i].faces,all_triangles=True)
            x=gap(b,self.p.tool)
            print(d,v(points[i].mean(axis=0)),v(x[0]*1000),v(x[1]*1000),round(x[-1]*1000,3),section(points[i]).round(3),'min',points[i][:,1].min().round(3))
if __name__=='__main__':
    p=Pads(bpy.context.scene);prep(p)
    k=Contact(p)
    for t in np.arange(0,1.01,.2):
        print('t',t);k.inspect(*k.relative(t))
