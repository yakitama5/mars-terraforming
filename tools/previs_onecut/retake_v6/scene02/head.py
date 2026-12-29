"""根と三脚の位置を保ち、籾の付く範囲と芒を広げる。追加の9本は元の寸法。"""
import numpy as np


def develop(xyz):
    p=np.array(xyz,float)
    # 元の茎の二次曲線に対する偏差だけを太く。下の茎を短くし実の列に長さを譲る。
    z=p[:,2].copy()
    t=np.clip(2*z/(.634+np.sqrt(.634**2-.052*z)),0,1)
    v=np.column_stack([.066*t*t-.018*t,.012*t])
    p[:,:2]+=(p[:,:2]-v)*.36*np.clip((z[:,None]-.40)/.07,0,1)
    p[:,2]=.743*np.minimum(z,.472)+1.515*np.maximum(z-.472,0)
    return p


def apply(seed,lens):
    pos,faces,slots=lens.GEOMETRY
    v=develop(pos)
    lens.GEOMETRY=(v,faces,slots)
    seed.data.vertices.foreach_set('co',v.astype('f').ravel())
    keys=seed.data.shape_keys.key_blocks
    keys['Root'].data.foreach_set('co',v.astype('f').ravel())
    for i,s in enumerate(lens.AMPLITUDE):
        q=v.copy()
        q[:,i]+=s*(v[:,2]/.62)**2
        keys[f'Wind {i}'].data.foreach_set('co',q.astype('f').ravel())
    seed.data.update()
