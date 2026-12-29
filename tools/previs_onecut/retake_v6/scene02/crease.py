"""同一リグに限り、右上腕の細い折り返しの頂点を隣接辺に沿って逃がす。"""
from mathutils import Vector
from footing import get_xyz
import numpy as np

def settle(body):
    mesh=body.data
    p=get_xyz(mesh.vertices)
    # Tripo の並びは作り直しや UV 分割で変わるため、番号ではなく元の位置で特定。
    ids=[]
    for ref in ((24.170,-146.026,724.121),(26.123,-144.883,721.497)):
        matches=np.flatnonzero(np.linalg.norm(p*1000-ref,axis=1)<.05)
        assert len(matches)==1
        ids.append(int(matches[0]))
    i,j=ids
    delta=(p[j]-p[i])*.125
    if mesh.shape_keys:
        for key in mesh.shape_keys.key_blocks:key.data[i].co+=Vector(delta)
    mesh.vertices[i].co+=Vector(delta)
    mesh.update()
    return dict(vertex=i,neighbor=j,mm=float(np.linalg.norm(delta)*1000))
