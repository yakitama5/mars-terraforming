"""測定済み細分による縫い目の取り合わせ。下端の浮き、面法線、隣接リングの反転。"""
from sections import np,json,OLD,ROOT
from PIL import Image,ImageDraw
import sys

def reconstruction(mesh,pattern):
    ix=pattern['ix']
    weights=pattern['weights']
    heights=pattern['height']
    xyz=mesh['xyz']
    tri=mesh['tri']
    near=tri[np.isin(tri,np.unique(ix)).any(1)]
    a,b,c=xyz[near].transpose((1,0,2))
    direction=np.cross(b-a,c-a)
    direction/=np.linalg.norm(direction,axis=1)[:,None]
    normals=np.zeros_like(xyz)
    for i in range(3):np.add.at(normals,near[:,i],direction)
    normals[ix]=normals[ix]/np.linalg.norm(normals[ix],axis=2)[:,:,None]
    n=(normals[ix]*weights[:,:,None]).sum(1)
    n/=np.linalg.norm(n,axis=1)[:,None]
    point=(xyz[ix]*weights[:,:,None]).sum(1)
    return point+n*(heights*.001)[:,None],n

def inspect(take):
    folder=ROOT/take
    band=np.load(ROOT/'turnback.npz')
    a,b,c,d=band['faces'].T
    for f in (110,120,130,190,230,270,290,307,325,350):
        mesh=np.load(folder/f'{32*f:07}.npz')
        p,n=reconstruction(mesh,band)
        tri=np.cross(p[b]-p[a],p[d]-p[a])
        tri/=np.linalg.norm(tri,axis=1)[:,None]
        dot=np.sum(tri*n[a],1)
        mask=(p[:,0]<.52)
        if not mask.any():continue
        lower=p[mask,2].min()*1000
        span=np.linalg.norm(p[a]-p[d],axis=1)*1000
        print(f,'minZ',round(lower,2),'slope',np.round(np.percentile(dot,[0,2,50,97,100]),2),np.round(np.percentile(span,[0,2,50,97,100]),2))
if __name__=='__main__':inspect(sys.argv[1])

def revision(name):
    from fitting import Patches
    from sections import regions
    labels=np.load(OLD/'topology.npz')['labels']
    pattern=np.load(ROOT/(name+'.npz'))
    quads=pattern['faces']
    triangles=np.vstack((quads[:,[0,1,2]],quads[:,[2,3,0]]))
    patch=Patches(triangles,np.arange(len(triangles)))
    masks=None
    for f in (120,190,230,270,290,307,325,350):
        mesh=np.load(ROOT/f'tailor01/{f*32:07}.npz')
        tri=mesh['tri']
        if masks is None:masks=regions(labels,tri)
        skin=Patches(tri,masks[0][tri[:,0]])
        skin.update(mesh['xyz'].astype(float))
        p,n=reconstruction(mesh,pattern)
        patch.update(np.ascontiguousarray(p))
        print(f,'skin',round(patch.gap(skin),3),'self',patch.gap(patch,True),'z_min',round(p[:,2].min()*1000,2))
