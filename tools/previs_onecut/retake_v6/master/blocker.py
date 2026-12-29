"""月光を遮る静物と人物。原板の実カメラで前景までの透過率を4×4点で積分。"""
import ctypes
import hashlib
from pathlib import Path
from functools import lru_cache
import numpy as np
from numpy.ctypeslib import ndpointer

HERE=Path(__file__).resolve().parent
AIR=HERE.parents[1]/'assets/v6_retake_assets/atmosphere'
N=4
def sha(path):
    with path.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()

@lru_cache(None)
def engine():
    handle=ctypes.CDLL(str(AIR/'room.dylib'))
    fn=handle.coverage
    integer=ctypes.c_int
    array=lambda typ:ndpointer(dtype=typ,flags='C_CONTIGUOUS')
    fn.argtypes=[integer,integer,integer,ctypes.c_double,array(np.float64),integer,array(np.float32),
                 integer,array(np.int32),array(np.uint8)]
    fn.restype=None
    return fn

def coverage(cam,points,indices,width=1280,height=720):
    assert not any(cam.get('shift',[0,0]))
    p=np.ascontiguousarray(points,dtype='f')
    i=np.ascontiguousarray(indices,dtype='i')
    assert p.shape[1]==i.shape[1]==3 and i.min()>=0 and i.max()<len(p)
    assert np.isfinite(p).all()
    m=np.linalg.inv(np.array(cam['camera_world'],'d'))
    pixels=np.zeros((height,width),'uint8')
    engine()(width,height,N,cam['lens_mm']/cam['sensor_mm'],m,len(p),p,len(i),i,pixels)
    return pixels

def export(shot,row,path,f):
    # 再撮では人物の頭髪と袖も実際の変形後の状態で測る。描画やリグの変更なし。
    import frame04
    ob=shot.sc.objects[frame04.BODY].evaluated_get(shot.office.depsgraph)
    m=np.array(ob.matrix_world)
    points=np.empty((len(ob.data.vertices),3),'f')
    ob.data.vertices.foreach_get('co',points.ravel())
    world=(points@m[:3,:3].T+m[:3,3]).astype('f')
    ob.data.calc_loop_triangles()
    tri=np.empty((len(ob.data.loop_triangles),3),'i')
    ob.data.loop_triangles.foreach_get('vertices',tri.ravel())
    dest=path.parent.parent/'mattes'/f'{f:04}.npz'
    dest.parent.mkdir(exist_ok=True)
    matte=coverage(row['camera'],world,tri)
    extras=[]
    for name in ['Sleeve turnback']:
        if name not in shot.sc.objects:continue
        part=shot.sc.objects[name].evaluated_get(shot.office.depsgraph)
        if part.hide_render:continue
        matrix=np.array(part.matrix_world)
        coords=np.empty((len(part.data.vertices),3),'f')
        part.data.vertices.foreach_get('co',coords.ravel())
        part.data.calc_loop_triangles()
        cells=np.empty((len(part.data.loop_triangles),3),'i')
        part.data.loop_triangles.foreach_get('vertices',cells.ravel())
        visible=coverage(row['camera'],coords@matrix[:3,:3].T+matrix[:3,3],cells)
        matte=np.maximum(matte,visible)
        extras.append(name)
    np.savez_compressed(dest,coverage=matte)
    row['foreground']=dict(sha256=sha(dest),points=len(world),triangles=len(tri),
                          subpixels=N*N,pixels=int((matte>0).sum()),program=sha(Path(__file__)),
                          engine=sha(AIR/'room.dylib'),parts=extras)

def static():
    from timeline import read,dump,BASE,prior,OLD,cv2
    label=read(AIR/'room.json')
    assert label['source']==sha(BASE/'assets/v4_retake_assets/scene04/stage01/room.blend')
    assert label['geometry']==sha(AIR/'room.npz') and label['script']==sha(HERE/'sight_room.py')
    pts,faces=[],[]
    nv=0
    with np.load(AIR/'room.npz')as items:
        for o in label['objects']:
            idx=str(o['i'])
            v=items['v'+idx]
            t=items['t'+idx]
            assert o['triangles']==len(t)
            pts.append(v)
            faces.append(t+nv)
            nv+=len(v)
    points=np.vstack(pts).astype('f')
    tri=np.vstack(faces).astype('i')
    dest=AIR/'aperture'
    dest.mkdir(exist_ok=True)
    frames=[]
    for f in range(1,250):
        path=(BASE/prior()[OLD[3]+f-1]['input']).with_suffix('.json')
        cam=read(path)['camera']
        cov=coverage(cam,points,tri)
        target=dest/f'{f:04}.png'
        assert cv2.imwrite(str(target),cov)
        frames.append(dict(f=f,sha=sha(target),camera=sha(path),filled=int((cov==255).sum()),
                           edge=int(((cov>0)&(cov<255)).sum())))
        if f in [1,15,28,60,74,120,153,205,220,230,249]:print(f,frames[-1]['filled'],frames[-1]['edge'],flush=True)
    dump(dest/'room.json',dict(source=sha(AIR/'room.json'),program=sha(Path(__file__)),subpixels=N*N,
           cpp=sha(HERE/'aperture.cpp'),engine=sha(AIR/'room.dylib'),triangles=len(tri),frames=frames))

if __name__=='__main__':static()
