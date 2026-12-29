"""低温外板から剥がれる氷。切り離す瞬間の機体速度、重力、空気抵抗、自転を引き継ぐ。"""
import numpy as np
from ascent import state

BURSTS=32
CHIPS=44
N=BURSTS*CHIPS

def limit(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)

class Ice:
    def __init__(self):
        rng=np.random.default_rng(506201969)
        parent=lambda lo,hi:np.repeat(rng.uniform(lo,hi,BURSTS),CHIPS)
        self.on=parent(364,511)+rng.uniform(0,12,N)
        angle=np.deg2rad(parent(78.2,119.6)+rng.normal(0.,1.57,N))
        self.radial=np.stack((np.cos(angle),np.sin(angle),np.zeros(N)),axis=1)
        self.right=np.cross(self.radial,np.array([0.,0.,1.]))
        h=parent(25.9,39.2)+rng.normal(0.,.31,N)
        self.local=h
        start=np.array([state(t) for t in self.on])
        self.origin=self.radial*6.592
        self.origin[:,2]=start[:,0]+h
        self.impulse=self.radial*rng.uniform(3.86,6.51,(N,1))+self.right*rng.normal(-.27,.72,(N,1))
        self.impulse[:,2]+=start[:,1]+rng.normal(.32,1.07,N)
        self.rng=rng.uniform(.0,6.28,(N,1))
        self.spin=rng.uniform(-9.6,13.4,(N,1))
        self.size=.013+.103*rng.power(.387,(N,1))
        self.drag=.293+.67*(1.-self.size/.117)
        self.g=np.array([0.,0.,-9.81])
        self.drift=np.array([-1.56,.318,.0])
        self.life=rng.uniform(1.27,2.85,(N,1))
        self.aspect=rng.uniform(.264,.85,(N,1))

    def flight(self,f):
        t=(f-self.on[:,None])/30.
        u=np.clip(t,0.,self.life)
        # 風に対する線形抵抗。剥がれ片が軽いほど終端速度は小さい。
        v_inf=self.drift+self.g/self.drag
        dist=-np.expm1(-self.drag*u)/self.drag
        p=self.origin+v_inf*u+(self.impulse-v_inf)*dist
        v=self.impulse+(v_inf-self.impulse)*self.drag*dist
        edge=self.size*limit(t*22.)*limit((self.life-t)*3.3)*limit((p[:,2:3]-2.4)*.62)
        return p,v,edge,u

    def shell(self,f):
        p,v,r,t=self.flight(f)
        bend=self.rng+self.spin*t
        along=self.radial*np.cos(bend)+np.array([.0,.0,1.])*np.sin(bend)
        up=np.cross(along,self.right)
        a=self.right*r*self.aspect
        b=along*r
        c=up*r*.129
        return p[:,None,:]+np.stack([a-b*.289,b+a*.32,-a+b*.446,-b,-c,c],axis=1),r

class Shed(Ice):
    def __init__(self,shot):
        super().__init__()
        import bpy,spray
        mesh=bpy.data.meshes.new('Angular ice shards')
        tris=[]
        for j in range(N):
            for i in range(4):
                p=j*6+i
                q=j*6+(i+1)%4
                tris.extend([(p,q,j*6+4),(q,p,j*6+5)])
        mesh.from_pydata([(0.,0.,0.)]*(N*6),[],tris)
        self.obj=spray.build(shot.sc,shot.cape.root,'Liquid oxygen tank | frost',mesh,spray.flakes())
        self.obj.hide_viewport=self.obj.hide_render=True
    def release(self,f):
        import spray
        pos,r=self.shell(f)
        ids=r[:,0]>0
        self.obj.hide_viewport=self.obj.hide_render=not ids.any()
        if not ids.any():return 0
        vel=(self.shell(f+.25)[0]-self.shell(f-.25)[0])*60.
        spray.animate(self.obj,f,pos,vel)
        return int(ids.sum())
