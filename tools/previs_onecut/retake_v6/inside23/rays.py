"""単一時刻の投影。遮蔽は三角形と視線の交差で判定する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from base import *
rest=np.load(out/'rest.npz')
fs=rest['f']
f=fs[np.isin(rest['g'],[56,60])[fs].all(1)]
ids=np.unique(f)
p=rest['p']
n=rest['n'][f].mean(1)
x,y,z=p[f].mean(1).T
h=(z<5)&(y>16)
nail=n>.3
thumb=(x>43)&(y>20)&(z>=5)&(z<34)
wood=np.load(out/'wood.npz')
shaft=contact_check.tree(wood['pts'],wood['faces'])
for label in sys.argv[sys.argv.index('--')+1:]:
    rows=[]
    folder=out/label
    folder.mkdir(exist_ok=True)
    for k in (600,620,639,655,675,685,687,688):
        camera=c.read(BASE/f'masterV6_01/frames/{k:04d}.json')['camera']
        a=np.load(out/f'{k}.npz')
        q=a['pts'] if label=='old' else np.load(folder/f'{k}.npz')['q']
        world=np.array(camera['camera_world'])
        pv=np.array(camera['projection'])@np.linalg.inv(world)@a['root']@np.diag([.001,.001,.001,1])
        proj=q[ids]@pv[:,:3].T+pv[:,3]
        scr=(proj[:,:2]/proj[:,3:]*[.5,-.5]+.5)*[1280,720]
        lo=np.floor(scr.min(0)).astype(int)
        hi=np.ceil(scr.max(0)).astype(int)
        eye=Vector((np.linalg.inv(a['root'])@world[:,3])[:3]*1000)
        tree=contact_check.tree(q,f)
        inv=np.linalg.inv(pv)
        coords=np.indices((hi[1]-lo[1]+1,hi[0]-lo[0]+1))[::-1]
        uv=coords.reshape(2,-1).T+lo+.5
        d=(uv/[640,-360]+[-1,1])@inv[:,:2].T+inv[:,3]
        dirs=d[:,:3]/d[:,3:]-np.asarray(eye)
        hits=np.full(len(dirs),-1)
        for i,vec in enumerate(dirs):
            ray=Vector(vec).normalized()
            _,_,j,dist=tree.ray_cast(eye,ray)
            if j is not None:
                if shaft.ray_cast(eye,ray,dist)[2] is None:hits[i]=j
        view=hits[hits>=0]
        row=dict(frame=k,total=len(view),nail=int(nail[view].sum()),terminal=int(h[view].sum()),thumb=int(thumb[view].sum()))
        rows.append(row)
        print(label,row,flush=True)
        np.savez(folder/f'view{k}.npz',hits=hits.reshape(coords.shape[1:]),low=lo,xyz=np.c_[x,y,z],nail=nail,terminal=h,thumb=thumb)
    c.write(folder/'view.json',rows)
