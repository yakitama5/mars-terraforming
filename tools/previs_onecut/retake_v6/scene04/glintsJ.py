"""I06j 計測専用。接写の幾何反射方向。画像は作らず、光源の直視と形状の連続性を調べる。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from opticsJ import camera,direction,ROOT,Q,origin,unit,np,json,BVHTree,Vector
def measure(name):
    dst=ROOT/name
    raw=np.load(dst/'assembly.npz')
    normal=np.load(dst/'normals.npz')
    p=raw['0p']
    t=raw['0t'][:,::-1]
    glass=raw['0m']!=0
    tree=BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
    lights=json.loads((dst/'lightJ.json').read_text())['light']
    strip=lights['Window strip']
    center=np.array(strip['location'])
    axis=unit(np.array([-703.,611.,1096.])-center)
    right=unit(np.cross(axis,[0.,0.,1.]))
    up=np.cross(right,axis)
    def survey(box,step=1):
        x0,y0,x1,y1=box
        hits=[]
        tested=0
        for y in range(y0,y1,step):
            for x in range(x0,x1,step):
                d=direction(x+.5,y+.5)
                pt,n,k,r=tree.ray_cast(camera,d)
                tested+=1
                if pt is not None and glass[k]:hits.append([x,y,k,*pt,*d])
        result=dict(box=box,step=step,rays=tested,glass_first=len(hits))
        if not hits:return result
        rows=np.asarray(hits)
        tri=t[rows[:,2].astype(int)]
        a,b,c=p[tri].transpose(1,0,2)
        pt=rows[:,3:6]
        d=rows[:,6:9]
        area=np.cross(b-a,c-a)
        w=np.column_stack([np.einsum('ij,ij->i',np.cross(u-pt,v-pt),area) for u,v in [(b,c),(c,a),(a,b)]])
        w=np.clip(w/np.einsum('ij,ij->i',area,area)[:,None],0.,1.)
        w/=w.sum(1)[:,None]
        roll=(w*normal['Rolled edge'][tri]).sum(1)
        shade=unit((normal['normal'][tri]*w[:,:,None]).sum(1))
        bounce=(d-2.*shade*np.sum(shade*d,1)[:,None])@Q
        loc=pt@Q+origin
        r=((center-loc)@axis)/(bounce@axis)
        h=loc+r[:,None]*bounce-center
        crossing=(r>0)&(np.abs(h@right)<strip['size']*500)&(np.abs(h@up)<strip['size_y']*500)
        result.update(roll=int(np.sum(roll>.5)),strip_hits=int(np.sum(crossing)),
                      strip_at_roll=int(np.sum(crossing&(roll>.5))),facing_wrong=int(np.sum((shade*d).sum(1)>0)))
        shading=(shade*d).sum(1)
        geometric=(unit(area)*d).sum(1)
        result.update(max_geometric_dot=float(geometric.max()),max_shading_dot=float(shading.max()),
                      grazing=[(int(rows[i,0]),int(rows[i,1]),float(geometric[i]),float(shading[i])) for i in np.flatnonzero(shading>0.)][:40])
        for idx,row in enumerate(result['grazing']):
            x,y=row[:2]
            silhouette=False
            for i in (-1,0,1):
                for j in (-1,0,1):
                    other=tree.ray_cast(camera,direction(x+.5+i,y+.5+j))[2]
                    if other is None or not glass[other]:silhouette=True
            result['grazing'][idx]=[*row,silhouette]
        grid=np.full((y1-y0,x1-x0),-1,int)
        grid[(rows[:,1]-y0).astype(int),(rows[:,0]-x0).astype(int)]=np.arange(len(rows))
        samples=[]
        for a,b in [(grid[step:,:],grid[:-step,:]),(grid[:,step:],grid[:,:-step])]:
            keep=(a>=0)&(b>=0)
            q=a[keep]
            k=b[keep]
            valid=np.linalg.norm(pt[q]-pt[k],axis=1)<1.5*step
            samples.extend(np.degrees(np.arccos(np.clip((bounce[q]*bounce[k]).sum(1)[valid],-1.,1.))).tolist())
        result.update(pairs=len(samples),mirror_degrees=np.percentile(samples,[50.,95.,99.,100.]).tolist())
        return result
    out={}
    for key,box in [('arrow',(378,142,411,177)),('lip',(728,226,748,246)),('band',(544,204,583,217)),
                    ('rim',(1080,245,1145,300)),('overview',(0,0,1280,420))]:
        out[key]=survey(box,1)
        print(key,str(out[key])[:475])
    (dst/'glints.json').write_text(json.dumps(out,indent=2))
    (dst/'glintsJ.py').write_bytes(Path(__file__).read_bytes())
if __name__=='__main__':
    name=sys.argv[-1]
    assert name in [f'fit{i}'for i in range(53,60)]
    measure(name)
