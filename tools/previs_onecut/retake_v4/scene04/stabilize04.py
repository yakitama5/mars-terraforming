import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tripod04 import *
def project(A,t):return A@tangents(t)
def osample(t,pegs):
    return np.interp(t,np.arange(0,len(pegs))/(len(pegs)-1),pegs)
class Stable(Solver):
    def __init__(self,p):
        super().__init__(p)
        m=self.m
        self.web=[]
        for d in ('Thumb1','Thumb2','Hand','Index1'):
            g=m.idx[np.isin(m.idx,p.regions['R_'+d].vertices)]if d!='Hand'else m.idx[p.labels[m.idx]=='R_Hand']
            indices=np.where(np.isin(m.idx,g))[0]
            indices=indices[m.matrix[indices,3::4].sum(axis=1)>.9995]
            self.web.append(indices)
        self.tm=m.matrix[np.concatenate(self.web)]
        self.split=np.cumsum([len(a)for a in self.web])[:-1]
        self.W[1,0,1]=write_angles(p)[1,0,1]
        self.P[1,0,2]=1
        self.P[0,0,2]=6
        self.P[4,0,2]=11
    def relative(self,t):
        q0=tool_axes(0,0).inverted()@axes('R',2,0,56.)
        q1=self.p.part.to_quaternion()
        q=turn(q0,q1,t)
        a=(1.-t)*self.P+t*self.W
        start=self.pos(q0,self.P,np.zeros(3))
        initial=np.array([0,9,48])-np.mean([tip.mean(axis=0)for tip in start[::2]],axis=0)
        off=(1.-t)*initial+t*numeric(self.p.part.translation)*1e3
        return q,a,off
    def step(self,t,seed=None):
        self.ref=self.relative(t)
        u=curve(t,.04,.90)
        m=curve(t,0,.68)
        angles0=np.array([147+16*u,39-55*m,34-137*u])
        gaps=np.array([.19+.04*t,17*(1.-m)+.17,.205+.06*t])
        W=self.ref[1]
        b=np.array([W[j,i,h]for j,i,h in self.dof])
        l=np.tile([3,-11.95,4,3],3).astype(float);l[8:]=[-37,-8,-4.8,-4.8]
        h=np.tile([60,11.95,62,44],3).astype(float);h[8:]=[15,37,53,51]
        lo=np.r_[[-82]*3,[-33]*3,l-b];hi=np.r_[[82]*3,[33]*3,h-b]
        k=np.zeros(18)if seed is None else seed.copy()
        st=np.minimum(np.maximum(k,lo+.0001),hi-.0001)
        d=np.r_[[25]*3,[14]*3,[10,6,11,12]*3]
        u=curve(t,0,.96)
        on=1-curve(t,0,.17)
        radial=np.array([15.,14.,13.])+gaps
        targets=np.column_stack((tangents(angles0).T*radial[:,None],np.array([33.6,45-(1-u)*18,62.])))
        w1=osample(t,[37,32,24,10,-5,-16,-16])
        w2=osample(t,[30,20,8,-12,-39,-53,-60])
        # 親指を柄の外側に回す。軸と母指基節の距離も残す。
        def cost(k):
            q,a,off=self.unpack(k)
            pts=self.pos(q,a,off)
            web=self.tm@self.m.aux[:,:3].transpose(0,2,1).reshape((-1,3))
            w=np.split((1000*web)@numeric(q.to_matrix()).T+off,self.split)
            r=np.array([v.mean(axis=0)for v in pts])-targets
            terms=[r.flatten()/np.array([3,2,2,6,6,4,3,2,2]),k/d*(.9+15*curve(t,.52,.5)),(k-st)/d*.48,
                np.array([min(0,x[:,1].min()+4.0)*on for x in pts])*6,
                [min(0.,a[1,0,2]-a[0,0,2]+6.4)*9],
                [min(0.,project(x[:,:2],th).min()-4.75)*2*(1-curve(t,.63,.37)) for x,th in zip(w[:2],[w1,w2])],
                [min(0.,(np.linalg.norm(x[:,:2],axis=1)+np.maximum(0,x[:,2]-185)).min()-5.5)*3 for x in w[2:]]]
            for i,x in enumerate(pts):
                terms.append([(sat(x)-gaps[i])*(15 if i!=1 or t>=.54 else 1.25),
                              (slip(x,angles0[i])-[32.4,47.4,63.5][i])*(.32 if i!=1 or t>=.54 else .08)])
            return np.concatenate(terms)
        def jac(k):
            c=cost(k)
            return np.array([(cost(k+delta)-c)/.008 for delta in np.eye(len(k))*.008]).T
        res=self.least(cost,st,jac=jac,bounds=(lo,hi),max_nfev=34,ftol=.0001,xtol=.00008)
        return res.x,self.unpack(res.x),res.cost
if __name__=='__main__':
    import tripod04
    tripod04.Solver=Stable
    p=Pads(bpy.context.scene);prep(p)
    solve(p,int(sys.argv[-1]))
