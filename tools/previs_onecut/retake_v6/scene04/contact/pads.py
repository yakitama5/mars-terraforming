import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fitting import *
from rehearsal import corrections
class Right(Jaw):
    def __init__(self,f=121):
        self.f=f
        src=np.load(OLD/'stencil.npz')
        self.digits=[str(n) for n in src['Rkeys'][1:]]
        self.offset=np.array([src[n]for n in self.digits]).reshape(5,4,4,4)
        self.scales=np.array([src[n+'_size']for n in self.digits]).reshape(5,4,3)
        self.idx=src['Ridx']
        self.basis=src['Rmatrix'].astype(float)
        data=np.load(OLD/f'mesh/{f*32:07}.npz')
        self.points=data['xyz'].astype(float)
        tri=data['tri']
        tags=np.load(OLD/'topology.npz')['labels']
        pen=np.load(OLD/'topology.npz')['pencil']
        self.face=Patches(pen,np.arange(len(pen)))
        self.face.update(data['pen'].astype(float))
        self.pads={s:Patches(tri,np.char.startswith(tags,'R_'+s)[tri].any(1)) for s in ('Index','Mid','Thumb','Pinky','Ring')}
        self.hand=Patches(tri,np.isin(np.arange(len(tags)),self.idx)[tri].any(1))
        with (OLD/'complete.jsonl').open()as log:
            row=next(r for r in map(json.loads,log)if r['f']==f)
        meta=json.loads((OLD/'animated.json').read_text())
        self.angles=np.array([row['angles'][n]for n in self.digits if not n.endswith('4')]).reshape(5,3,3)
        self.wrist=np.array(row['angles']['R_PalmControl'])
        self.origin=np.array(row['arms']['R_Hand'][0])
        self.guide=rotation(row['arms']['R_Forearm'][1])@rotation(meta['neutral']['R'])
        self.frame=rotation(meta['palm']['R']).T
        self.base=self.place(self.wrist,self.angles)
        self.original=self.points[self.idx].copy()
def correct(case,f):
    a=case.angles.copy()
    w=case.wrist.copy()
    d=corrections(f)
    for j,k in enumerate(case.digits):
        if k in d:a[j//4,j%4,0]+=d[k]
    if case.__class__==Jaw:w[0]+=d['L_PalmControl']
    return w,a
def gradients():
    for case,f in [(Right(290),290),(Jaw(121),121)]:
        w,a=correct(case,f)
        print('base',case.sample(w,a))
        for i,k in enumerate(['Index','Mid','Thumb']):
            m=[0,1,4][i]
            row=[]
            for j in range(3):
                v=a.copy()
                v[m,j,0]+=.2
                row.append(case.sample(w,v)[i])
                v[m,j,0]-=.4
                row.append(case.sample(w,v)[i])
            print(k,row)
if __name__=='__main__':gradients()
def grip_delta():
    case=Right(290)
    w,base=correct(case,290)
    print('base',base[:,:,0].round(2))
    for g in (-1,-.75,-.5,-.25,.25,.5,.75,1):
        a=base.copy()
        vector=[]
        for j,i,delta,key,sign,target in [(0,0,[.83,0.,4.8],1,-1,.18),(1,1,[1.57,0.,4.2],1,1,.22),(2,4,[0.,-1.6,2.9],0,1,.21)]:
            a[i,:,0]+=np.array(delta)*g
            center=a[i,key,0]
            low,high=-4.,4.
            for _ in range(9):
                mid=(low+high)*.5
                a[i,key,0]=center+mid
                gap=case.sample(w,a)[j]
                if (gap-target)*sign>0:high=mid
                else:low=mid
            vector.append(mid)
        print(g,np.round(vector,3),np.round(case.sample(w,a),3))
def index_delta():
    case=Jaw(121)
    w,base=correct(case,121)
    lab=np.load(OLD/'topology.npz')['labels']
    tris=case.pads['Index'].tri
    for i,k in [(0,0),(-6,9),(-10,14),(-13,16),(-15,13),(-8,7),(8,-9),(11,-15),(5,3),(0,13),(0,-13),(-10,0),(10,0)]:
        a=base.copy()
        a[0,0,0]+=i
        a[0,2,0]+=k
        lo,hi=-26.,25.
        for _ in range(10):
            x=(lo+hi)/2
            a[0,1,0]=base[0,1,0]+x
            gap=case.sample(w,a)[0]
            if gap<.21:hi=x
            else:lo=x
        d=case.sample(w,a)
        near=case.points[tris]
        area=.5*1.e6*np.linalg.norm(np.cross(near[:,0]-near[:,1],near[:,0]-near[:,2]),axis=1)
        data=np.zeros(15)
        lib.pair_distance(case.pads['Index'].buf,case.face.buf,0,.01,data.ctypes.data)
        ix=np.linalg.norm(near.mean(1)-data[3:6],axis=1)<.017
        total=0
        for j in np.where(ix)[0]:
            v=Patches(tris,np.array([j]))
            v.update(case.points)
            if v.gap(case.face)<.71:total+=area[j]
        print(i,k,round(x,2),np.round(d,2),round(total,1),lab[tris[int(data[1]),0]])
