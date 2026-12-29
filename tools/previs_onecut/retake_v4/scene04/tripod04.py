"""実指腹の線形細分で拘束を解き、鉛筆接触を照合して中割を作る。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from jaw04 import *

# 指腹の凸包に対する六角柱の分離平面。最後に実三角面で照合する。
theta=np.arange(0.,360.,3.)
n2=tangents(theta)
r2=4.5*np.cos(np.radians((theta+30)%60-30))
def sat(tip):
    return (np.min(tip[:,:2]@n2,axis=0)-r2).max()
def slip(tip,theta):
    d=tip[:,:2]@tangents(theta)
    wt=np.exp(-np.clip((d-d.min())*1.8,0,80))
    return (tip[:,2]@wt)/wt.sum()
def calibrated(t):
    # 紙面から離れるときに指腹が軸の周りへ回る。中指の到着後は挟持を維持。
    u=curve(t,.02,.87)
    m=curve(t,.02,.54)
    return np.array([35+124*u,36-52*m,145+104*u]),np.array([.22+.03*t,21.4*(1.-m)+.22,.235+.06*t])
class Solver(Contact):
    dof=[(j,i,k)for j in (0,1,4)for i,k in [(0,0),(0,2),(1,0),(2,0)]]
    def __init__(self,p):
        super().__init__(p)
        self.least=scipy()
        self.W[1,0,1]=3.94
        # 初期の補正量は先に与え、未拘束成分だけを少し直す。
        self.P[0,0,2]=11.2
        self.P[0,1,0]=25.
        self.P[4,0,2]=11.
        self.P[4,0,0]=-10.
        self.P[1,0,1]=3.
        self.P[1,1,0]=49
        self.P[0,0,0]=16.
    def unpack(self,k):
        q0,a0,o0=self.ref
        q=q0@rot(*k[3:6])
        a=a0.copy()
        for v,(j,i,h) in zip(k[6:],self.dof):a[j,i,h]+=v
        return q,a,(o0+k[:3])
    def step(self,t,seed=None):
        self.ref=self.relative(t)
        angles0,gaps=calibrated(t)
        W=self.ref[1]
        b=np.array([W[j,i,h]for j,i,h in self.dof])
        l=np.tile([3,-11.95,4,3],3).astype(float);l[8:]=[-37,-6,-4.8,-4.8]
        h=np.tile([60,11.95,62,44],3).astype(float);h[8:]=[15,37,53,51]
        lo=np.r_[[-34]*3,[-12]*3,l-b];hi=np.r_[[34]*3,[12]*3,h-b]
        k=np.zeros(18)if seed is None else seed.copy()
        st=np.minimum(np.maximum(k,lo+.0001),hi-.0001)
        d=np.r_[[15]*3,[7]*3,[8,6,10,10]*3]
        # 母指付け根と末端は一定の太さ。PIPを深く入れず、柄と紙を避ける。
        u=curve(t,0,.96)
        dz=curve(t,0,.3)
        on=1-curve(t,0,.17)
        radial=np.array([15.,14.,13.])+gaps
        targets=np.column_stack((tangents(angles0).T*radial[:,None],np.array([33.6,45+(1-u)*16,62.])))
        def cost(k):
            q,a,off=self.unpack(k)
            pts=self.pos(q,a,off)
            r=(finger_cent:=np.array([v.mean(axis=0)for v in pts]))-targets
            terms=[r.flatten()/np.array([3,2,2,6,6,4,3,2,2]),k/d*.8,(k-st)/d*.35,
                np.array([min(0,x[:,1].min()+4.1)*on for x in pts])*5]
            for i,x in enumerate(pts):
                terms.append([(sat(x)-gaps[i])*(15 if i!=1 or t>=.54 else 1.25),
                              (slip(x,angles0[i])-[32.4,47.4,63.5][i])*(.28 if i!=1 or t>=.54 else .08)])
            return np.concatenate(terms)
        def jac(k):
            c=cost(k)
            return np.array([(cost(k+delta)-c)/.007 for delta in np.eye(len(k))*.007]).T
        res=self.least(cost,st,jac=jac,bounds=(lo,hi),max_nfev=26,ftol=.0001,xtol=.00008)
        return res.x,self.unpack(res.x),res.cost
    def status(self,t,solution):
        q,a,off=solution
        r=self.m.points(a)@numeric(q.to_matrix()).T+off/1000
        r0=np.zeros((len(self.p.labels),3));r0[self.m.idx]=r
        for d in NAMES:
            a0=gap(fingertree(self.p,r0,d),self.p.tool)
            print(d[0],v(a0[1]*1000),round(a0[-1]*1000,3),end=' ')
        region=self.p.regions['R_hand']
        g=region.tree(r0)
        hits=[(i,j)for i,j in g.overlap(g)if i<j and set(region.faces[i]).isdisjoint(region.faces[j])]
        print('overlap',len(g.overlap(self.p.tool)),len(hits),'paper',round(float(r[:,1].min()*1000),2),flush=True)
def solve(p,nn):
    app=Solver(p)
    last=None
    rows=[]
    for i in range(nn+1):
        t=i/nn
        k,ans,res=app.step(t,last)
        last=k
        q,a,off=ans
        print('T',round(t,4),round(res,3),end=' ')
        app.status(t,ans)
        rows.append(dict(t=t,off=off.tolist(),q=list(q),a=a.tolist(),k=k.tolist(),res=res))
        dump(HAND/'tripod.json',rows)
if __name__=='__main__':
    p=Pads(bpy.context.scene);prep(p)
    solve(p,int(sys.argv[-1]))
