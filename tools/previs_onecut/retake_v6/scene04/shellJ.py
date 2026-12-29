"""候補の実三角形を検査。姿勢別の光線は opticsJ.py。"""
from fitting import ROOT,Patches,lib,json,np
from instrument_faces import facets
from seattools04 import mass,support
from itertools import combinations
import sys

def angle(q,t):
    a,b,c=q[t].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    n/=np.linalg.norm(n,axis=1,keepdims=True)
    i=t.ravel()
    j=np.roll(t,1,axis=1).ravel()
    e=np.minimum(i,j)*len(q)+np.maximum(i,j)
    order=e.argsort()
    keep=np.where(np.diff(e[order])==0)[0]
    x,y=order[keep]//3,order[keep+1]//3
    deg=np.degrees(np.arccos(np.clip((n[x]*n[y]).sum(1),-1.,1.)))
    worst=int(np.argmax(deg))
    return dict(max_deg=float(deg.max()),median=float(np.median(deg)),p99=float(np.percentile(deg,99)),
        pair=[int(x[worst]),int(y[worst])],worst_mm=a[x[worst]].tolist(),over_90=int((deg>90.).sum()),over_140=int((deg>140.).sum()))
def run(name):
    assert name in [f'fit{i}'for i in range(53,60)]
    folder=ROOT/name
    mesh=np.load(folder/'assembly.npz')
    data={}
    pieces={}
    surface={}
    order='Lamp Sleeve Washer Bulb Coil Handle Feed Ceramic LPin RPin'.split()
    for i,key in enumerate(order):
        p=mesh[str(i)+'p']
        t=mesh[str(i)+'t'].astype('i')
        if key=='Lamp':
            m=mesh['0m']
            pieces['glass']=(p,t[m!=0])
            pieces['metal']=(p,t[m==0])
        else:pieces[key]=(p,t)
    for key,(p,t) in pieces.items():
        rec=facets(p[:,[1,0,2]],t,np.zeros(len(t)))
        rec['dihedral']=d=angle(p,t)
        data[key]=rec
        print(key,*[rec[k] for k in ('count','open_edges','multiple','winding','collapsed','flips')],round(rec['self_mm'],5),round(d['max_deg'],2),d['over_90'],np.round(d['worst_mm'],2))
        g=surface[key]=Patches(t,np.arange(len(t)))
        g.update(p*.001)
    pairs={}
    for a,b in combinations(surface,2):
        d=np.zeros(15)
        n=lib.pair_distance(surface[a].buf,surface[b].buf,0,.03,d.ctypes.data)
        record=dict(count=int(n),mm=float(d[0]*1000),points_mm=(1000*d[3:9]).tolist())
        pairs[a+'/'+b]=record
        if n or d[0]<.0008:print(a,b,n,round(d[0]*1000,5),np.round(d[3:6]*1000,2))
    q=np.vstack([p for p,t in pieces.values()])
    tri=np.vstack([t+off for off,(p,t)in zip(np.cumsum([0]+[len(p)for p,t in pieces.values()]),pieces.values())])
    centroid,vol=mass(q,tri)
    desk=support(q,centroid,.01)
    print('desk',q[:,2].min()+277.,centroid,desk['margin'])
    raw=np.load(ROOT/'fit49/assembly.npz')
    old=angle(raw['0p'],raw['0t'][raw['0m']>0])
    (folder/'joints.json').write_text(json.dumps(dict(parts=data,pairs=pairs,center=centroid.tolist(),base=desk,prior=old),indent=2))
    return data,pairs
if __name__=='__main__':run(sys.argv[1])
