"""採用カメラから、各時刻の棚・本・窓・人物を同じ副画素で手前まで積分。"""
from pathlib import Path
import hashlib
import json
import numpy as np
import blocker

STATIC=blocker.AIR/'room.json'
SHELF=('WS_Shelf_', 'WS_LeftBooks_', 'WS_RightBooks4K_', 'WS_RightShelf_', 'WS_RightWall_Bookcase')
PROGRAM=Path(__file__)

def collect(shot,names):
    graph=shot.office.depsgraph
    points,indices,nv=[],[],0
    parts={}
    shape=hashlib.sha256()
    for name in names:
        if name not in shot.office.objects:
            assert not name.startswith(SHELF),name
            continue
        o=shot.office.objects[name].evaluated_get(graph)
        if o.hide_render or not o.visible_camera or o.type!='MESH':continue
        m=np.array(o.matrix_world)
        v=np.empty((len(o.data.vertices),3),np.float32)
        if not v.size:continue
        o.data.vertices.foreach_get('co',v.ravel())
        v=np.ascontiguousarray(v@m[:3,:3].T+m[:3,3],dtype='f')
        o.data.calc_loop_triangles()
        tri=np.empty((len(o.data.loop_triangles),3),np.int32)
        if not tri.size:continue
        o.data.loop_triangles.foreach_get('vertices',tri.ravel())
        parts[name]=len(tri)
        shape.update(name.encode())
        shape.update(v)
        shape.update(tri)
        points.append(v)
        indices.append(tri+nv)
        nv+=len(v)
    return np.vstack(points),np.vstack(indices),parts,shape.hexdigest()

def export(shot,row,path,f):
    import frame04
    names=[o['name']for o in json.loads(STATIC.read_text())['objects']]
    names.extend([frame04.BODY,'Sleeve turnback'])
    v,t,parts,key=collect(shot,names)
    assert frame04.BODY in parts and sum(n.startswith('WS_LeftBooks_')for n in parts)==6,parts
    assert 'WS_Win_SillMain'in parts
    matte=blocker.coverage(row['camera'],v,t)
    dest=path.parent.parent/'mattes'/f'{f:04}.npz'
    dest.parent.mkdir(exist_ok=True)
    np.savez_compressed(dest,coverage=matte)
    row['foreground']=dict(sha256=blocker.sha(dest),points=len(v),triangles=len(t),mesh=key,
        subpixels=blocker.N**2,pixels=int((matte>0).sum()),program=blocker.sha(Path(blocker.__file__)),
        engine=blocker.sha(blocker.AIR/'room.dylib'),parts=parts,union=blocker.sha(PROGRAM),
        inventory=blocker.sha(STATIC))
    print('VERIFIED aperture',f,len(parts),len(t),flush=True)
