"""顎側面と左手の間隔を指節ごとに測り、手関節と袖の位置を同時に解く。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pose04 import *
from weights04 import Map
from jaw04 import scipy
from chin04 import Test
def bent(index,mid,ring,pink,thumb):
    a=np.zeros((5,3,3))
    for j,values in enumerate((index,mid,ring,pink)):
        a[j,:,0]=-np.array(values)
        a[j,0,2]=[-4,-2,1,4][j]
    a[4]=thumb
    return a
A=bent((23,34,15),(28,41,21),(34,47,26),(40,52,29),((4,0,-8),(-10,0,1),(-8,0,0)))
def shift(q,e):
    return rot(*e)@q
def limbs(rig,side):
    return rig.segment[side+'_Forearm'].length,rig.segment[side+'_Hand'].length
def base(rig):
    rig.point(115)
    row=rig.side['L']
    return row
class Support:
    def __init__(self,rig,skin):
        self.rig=rig;self.c=skin
        self.map=Map(np.load(HAND/'stencil.npz'),'L')
        self.ref=base(rig)
        points=skin.vertices()
        head=skin.regions['head'];self.head=head.tree(points)
        self.digits=[np.where(np.isin(self.map.idx,skin.regions['L_'+d].vertices))[0]for d in DIGITS]
        self.intervals=[np.where(np.isin(self.map.idx,skin.regions['L_'+d].vertices))[0]for d in ('Index1','Index2','Index3','Mid1','Mid2','Mid3','Ring','Pinky','Thumb')]
        self.S=self.ref['shoulder']
        self.H=self.ref['wrist']
        self.P=self.ref['elbow']
        self.q=self.ref['q']
        self.length=limbs(rig,'L')
        self.basis=rig.palm['L']
        self.least=scipy()
    def state(self,x):
        a=A.copy()
        for j in range(4):
            a[j,0,0]-=x[7+j]
            a[j,1,0]-=.65*x[7+j]
            a[j,2,0]-=.31*x[7+j]
        a[4,0,:]+=x[11:14]
        a[4,1,0]-=x[14]
        H=self.H+Vector(x[:3])*.001
        Q=shift(self.q,x[3:6])
        pole=self.P+Vector((x[6]*.001,0.,0.))
        E=elbow(self.S,H,pole,*self.length)
        return H,Q,E,a
    def closest(self,vertices,indices):
        x=vertices[indices]
        # 粗探索では顎を含む立方体と各指の支配節を限定する。
        ix=np.where((x[:,0]>.296)&(x[:,2]>1.069)&(x[:,1]<.626))[0]
        if not len(ix):return .09,np.array([.31,.55,1.11]),np.array([-1.,0.,0.])
        target=x[ix]
        answer=[]
        for v0 in target:
            p,n,i,d=self.head.find_nearest(v0)
            signed=d if n.dot(Vector(v0)-p)>0 else -d
            answer.append((signed,v0,n))
        return min(answer,key=lambda u:u[0])
    def solve(self,x0):
        group=[idx[::4]for idx in self.intervals]
        def cost(x,detail=False):
            H,Q,E,a=self.state(x)
            vertices=self.map.points(a)@numeric(Q.to_matrix()).T+numeric(H)
            q=Q@self.basis
            d=q.inverted()@(H-E).normalized()
            ang=np.degrees(np.arctan2([d.z,d.x],d.y))
            desired=np.array([.344,.555,1.124])
            sample=[self.closest(vertices,idx)for idx in (self.intervals if detail else group)]
            g=np.array([e[0]*1000 for e in sample])
            support=min(sample[:2],key=lambda k:k[0])
            if detail:print('x',np.round(x,2),'angles',ang.round(2),'gaps',g.round(2),'at',v(support[1]),v(support[2]),'elbow',v(E))
            return np.r_[x/np.array([35,32,32,25,25,32,44,27,25,25,25,24,24,24,24]),
                       np.minimum(g-1,0)*9,(min(g[:2])-.97)*1.6,
                       (support[1]-desired)*np.array([28,28,42]),
                       min(g[3:6])/9.,min(g[8],45)/16.,(E.z-self.P.z)*4000,
                       ang/[12.,10.],np.maximum(abs(ang)-[18.,12.],0)*3]
        def jac(x):
            f=cost(x)
            return np.array([(cost(x+d)-f)/.06 for d in np.eye(len(x))*.06]).T
        result=self.least(cost,x0,jac=jac,bounds=([-90]*7+[-15]*4+[-20]*3+[-10],[90]*7+[30,25,17,10,20,20,20,20]),max_nfev=35)
        cost(result.x,True)
        return result.cost,result.x
def test(rig,skin):
    s=Support(rig,skin)
    poses=[]
    for yaw,pitch,roll in ((-3,-3,-10),(-4,-7,-14),(-10,13,8),(-7,-5,-20),(10,-18,52),(-4,-12,-37),(12,-8,27),(-16,0,30)):
        x=np.array([-12.,-5.,-5.,yaw,pitch,roll,-28.,23.,14.,7.,5.,0.,0.,0.,0.])
        try:
            value,k=s.solve(x)
            print('score',round(value,2),flush=True)
            H,Q,E,a=s.state(k)
            poses.append(dict(score=value,offset=list(H-s.H),turn=list(s.q.inverted()@Q),pole=list(E),digits=a.tolist(),k=k.tolist()))
        except Exception as err:print('error',repr(err))
    dump(HAND/'supports.json',poses)
if __name__=='__main__':
    sc=bpy.context.scene
    r=Test(sc);r.mode=1
    test(r,Areas(sc))
