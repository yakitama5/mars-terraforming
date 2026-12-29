"""袖裏で影の変化が大きいとき、実際に映る布にその変化が出るか測定する。"""
from pathlib import Path
import ctypes as ct
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent),str(HERE.parent/'cradle')]
from cloth_config import ASSETS, STORE, read, write, sha
from scan import inspect_rig, np, head, pose, skin_bounce, camera, fingers
import textile


def raster():
    # Blender 同梱 Python からV6の奥行き検査関数を利用する。
    fn = ct.CDLL(str(ASSETS/'v6_retake_assets/rest81/surface.dylib')).surfaces
    fn.argtypes = [ct.c_int]*4+[ct.c_void_p]*5
    fn.restype = ct.c_int
    return fn


def visible(fn, env, f):
    # 整数コマ間は最寄りのカメラを使い、前後の陰影を同じ動いた布の面に投影。
    # 手と左右の折り返しに隠れる布は除く。カメラの移動自体による差は測らない。
    view, p = camera(round(f))
    vtx, tri = [], []
    count = 0
    for ob in (env.body, env.sc.objects[fingers.BAND], env.sc.objects[fingers.LEFT]):
        mesh = ob.evaluated_get(env.shot.office.depsgraph)
        world = np.array(mesh.matrix_world)
        raw = fingers.read(mesh.data, 'position')
        xyz = (raw @ world[:3,:3].T + world[:3,3]) @ view[:3,:3].T + view[:3,3]
        x, y, z = xyz.T
        vtx.append(np.stack((640.-p*x/z,360.+p*y/z,-z),axis=1))
        tri.append(inspect_rig.faces(mesh.data)+count)
        count += len(xyz)
    p = np.ascontiguousarray(np.vstack(vtx),'f')
    t = np.ascontiguousarray(np.vstack(tri),'i')
    z = np.empty((720,1280),'f')
    face = np.empty_like(z,'i')
    bary = np.empty((*z.shape,3),'f')
    assert np.isfinite(p).all() and np.max(np.abs(p))<1.e6
    assert fn(1280,720,len(p),len(t),*(v.ctypes.data for v in (p,t,z,face,bary))) == 0
    mask = (face>=0) & (face<len(tri[0]))
    y,x = np.nonzero(mask)
    return t[face[mask]], bary[mask], x, y


def smooth(u):
    u = np.clip(u, 0., 1.)
    return u*u*u*(u*(6.*u-15.)+10.)


def verify(env):
    audit = read(STORE/'continuity.json')
    assert audit['shader'] == sha(HERE/'textile.py')
    controls = [(r['frame'],r['level']) for r in audit['controls']]
    fn = raster()
    head.install(env.shot)
    pose.apply(env.shot)
    skin_bounce.install(env.shot)
    textile.install(env.shot)
    rows = []
    prev = None
    for i,(f,amount) in enumerate(controls):
        if f<44. or f>177.:
            continue
        env.at(f)
        data = env.body.evaluated_get(env.shot.office.depsgraph).data
        if prev is None:
            arm = fingers.read(data,'Cuff weave')
            prev = fingers.read(data, 'C7 valley')
            continue
        current = fingers.read(data, 'C7 valley')
        if not amount:
            prev = current
            continue
        corners, weights, x, y = visible(fn,env,f)
        shirt = weights * arm[corners]
        weight = amount * smooth((shirt.sum(1)-.51)/.45)
        use = weight > 0.
        if use.any():
            def fold(v):
                depth = (v[corners[use]]*weights[use]).sum(1)
                return smooth((depth+.34)/2.53)*weight[use]*.213
            variation = np.abs(fold(current)-fold(prev))
            k = int(variation.argmax())
            rows.append(dict(frame=f, max_change=float(variation[k]),
                             p99=float(np.percentile(variation,99)),
                             above_03=int((variation>.03).sum()),
                             pixels=len(variation), location=[int(x[use][k]),int(y[use][k])]))
        prev = current
        if i%40==0:
            print('PROJECTION', i, f, rows[-1] if rows else None, flush=True)
    worst = max(rows,key=lambda r:r['max_change'])
    write(STORE/'shutter.json',dict(shader=audit['shader'], count=len(rows), worst=worst,
                                   frames=rows))
    print('VERIFIED', len(rows), worst, flush=True)


if __name__ == '__main__':
    inspect_rig.OUT = STORE
    inspect_rig.assemble(verify)
