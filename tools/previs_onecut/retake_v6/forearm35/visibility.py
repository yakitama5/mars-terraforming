"""inside23/rays.py と同じ爪・末節判定。握りへの射線を柄で遮る。"""
from mathutils import Vector
import contact_check
import numpy as np


def measure(k, camera, q, root, shaft, faces, ids, rest, folder):
    n=rest['n'][faces].mean(1)
    x,y,z=rest['p'][faces].mean(1).T
    nail = n>.3
    terminal = (z<5)&(y>16)
    thumb = (x>43)&(y>20)&(z>=5)&(z<34)
    world=np.array(camera['camera_world'])
    pv=np.array(camera['projection'])@np.linalg.inv(world)@root@np.diag([.001,.001,.001,1])
    proj=q[ids]@pv[:,:3].T+pv[:,3]
    scr=(proj[:,:2]/proj[:,3:]*[.5,-.5]+.5)*[1280,720]
    lo=np.floor(scr.min(0)).astype(int)
    hi=np.ceil(scr.max(0)).astype(int)
    eye=Vector((np.linalg.inv(root)@world[:,3])[:3]*1000)
    tree=contact_check.tree(q,faces)
    inv=np.linalg.inv(pv)
    coords=np.indices((hi[1]-lo[1]+1,hi[0]-lo[0]+1))[::-1]
    uv=coords.reshape(2,-1).T+lo+.5
    d=(uv/[640,-360]+[-1,1])@inv[:,:2].T+inv[:,3]
    dirs=d[:,:3]/d[:,3:]-np.asarray(eye)
    hits=np.full(len(dirs),-1)
    for i,vec in enumerate(dirs):
        ray=Vector(vec).normalized()
        _,_,j,dist=tree.ray_cast(eye,ray)
        if j is not None and shaft.ray_cast(eye,ray,dist)[2] is None:
            hits[i]=j
    view=hits[hits>=0]
    np.savez(folder/f'view{k}.npz',hits=hits.reshape(coords.shape[1:]),low=lo,
             nail=nail,terminal=terminal,thumb=thumb)
    return dict(frame=k,total=len(view),nail=int(nail[view].sum()),
                terminal=int(terminal[view].sum()),thumb=int(thumb[view].sum()))
