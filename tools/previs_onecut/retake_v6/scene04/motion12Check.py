from motion11Delta import *
from bearing08 import eye,OLD
tags=np.load(OLD/'topology.npz')['labels']
def inspect(k):
 old=read('motion11');d=read(k)
 print('issues',[(t,r['issues'])for t,r in d.items()if r['issues']][:5])
 for f in [138,140,144,146,150,156,165]:
    xyz=np.load(ROOT/k/f'{32*f:07}.npz')['xyz']
    e,r,foc=eye(f,'gesture08')
    def proj(q):
        u=(q-e)@r
        return u[:,:2]/u[:,2:]*[-foc,foc]
    A=proj(xyz[tags=='Head'])
    B=proj(xyz[np.char.startswith(tags,'L_Thumb')|np.char.startswith(tags,'L_Index')|np.char.startswith(tags,'L_Mid')])
    lim=100
    v=A[(A[:,1]>=B[:,1].min()-lim)&(A[:,0]<=B[:,0].max()+lim)]
    print(f,round(min((np.linalg.norm(B-q,axis=1).min() for q in v),default=lim),2),np.round(B.min(0),1),round(d[f]['floor'].get('paper/LElbow',[0])[0],2))
 for t in range(309,337):
    rr=d[t];a=old[t]
    print(t, *[round(v,3)for v in (rr['wrist']['L']['bend']-a['wrist']['L']['bend'],rr['d']['LIndex/ruler'],rr['d']['LMid/ruler'],rr['pads']['Thumb3'],rr['pads']['Pinky3'])])
if __name__=='__main__':inspect(sys.argv[1])
