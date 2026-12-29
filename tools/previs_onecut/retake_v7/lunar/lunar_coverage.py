"""撮像面の外周を月面まで延ばし、太陽の影と靴型の投影との離隔を調べる。"""
import numpy as np
from base06 import S, read, seal
from topography06 import sun
import eva
import slope10


def frustum(camera):
    world = np.array(camera['camera_world'])
    pos = world[:3,3]/S
    focal = camera['lens_mm']
    border = np.array([[18*u,10.125*v,-focal] for u in (-1.,1.) for v in (-1.,1.)])
    directions = border @ world[:3,:3].T
    assert directions[:,2].max()<0
    # 実際の地形より大きい±10mmでビューフラスタムを挟む。
    def corners(z):
        return pos+directions*((z-pos[2])/directions[:,2:3])
    return np.vstack((corners(-.010),corners(.010)))


def projection(stage,folder):
    sc = stage.sc
    initial = read(folder/'rail.json')['initial']
    aperture = frustum(initial)
    field = stage.field
    # 開口径と畳み込みの分を4mm広く取る。
    low,high = aperture[:,:2].min(0)-.004,aperture[:,:2].max(0)+.004
    a = field.a
    x,y = np.meshgrid(*(a[np.searchsorted(a,l)-1:np.searchsorted(a,h)+1] for l,h in zip(low,high)))
    floor = field.sample(x,y)
    pressure = slope10.pressure(x,y)
    assert not np.any(pressure) and np.max(abs(floor))<.008
    light = sun()
    # 手と靴のあいだの空間を影と誤判定しないよう、外形全体を囲まずに
    # 各三角形の3頂点すべてが撮影範囲の同じ外側にあることを確かめる。
    angle = np.arange(16)*np.pi/8
    axis = np.stack((np.cos(angle),np.sin(angle)))
    normal = np.vstack((axis,-light[:2]@axis/light[2]))
    assert abs(light@normal).max()<1e-10
    # 実際の太陽の直径0.53度による半影も含め、平行光線の中心方向に対して
    # 最も投影を広く見積もる。光路の最大長は太陽下端の入射角から算出。
    radius = stage.light.data.angle/2
    expansion = np.sin(radius)*np.linalg.norm(normal,axis=0)/(abs(light[2])-np.sin(radius))
    target = (aperture@normal).min(0) - .004
    meshes = [child for actor in (sc.objects[eva.SUIT],sc.objects[eva.HEAD])
              for child in actor.children_recursive if child.type=='MESH' and not child.hide_render]
    assert all(obj in meshes for obj in (stage.body,stage.shell,stage.glass,stage.plss))
    old = sc.frame_current
    dg = sc.view_layers[0].depsgraph
    gaps = []
    triangles = {}
    from movement06 import topology
    test = np.arange(1,95)[:,None] + np.array([-.25,0.,.25])
    for frame in test.ravel():
        sc.frame_set(int(frame),subframe=frame%1)
        separation = np.inf
        for item in meshes:
            evaluated = item.evaluated_get(dg)
            xyz = eva.located(evaluated.data,evaluated.matrix_world)/S
            if len(xyz):
                gaps_to_border = target - xyz@normal - np.maximum(0.,xyz[:,2:3]+.010)*expansion
                gap = gaps_to_border.min(0).max()
                if gap < .05:
                    if item.name not in triangles:
                        triangles[item.name] = topology(evaluated.data)
                    a,b,c = triangles[item.name].T
                    gap = np.minimum(np.minimum(gaps_to_border[a],gaps_to_border[b]),
                                     gaps_to_border[c]).max(axis=1).min()
                separation = min(separation,gap)
        gaps.append(float(separation*1e3))
    sc.frame_set(old)
    report = dict(samples=len(gaps),interval=[float(test.min()),float(test.max())],
                  objects=[m.name for m in meshes],axis=normal.tolist(),guard_mm=4.,
                  terrain_mm=[float(floor.min()*1000),float(floor.max()*1000)],
                  height_bounds_mm=[-10.,10.],solar_radius_deg=float(np.degrees(radius)),
                  footprint_nodes=x.size,boot_nodes=int(np.count_nonzero(pressure)),
                  separation_mm=min(gaps),nearest_frame=float(test.ravel()[np.argmin(gaps)]),
                  gaps_mm=gaps)
    seal(folder/'clearance.json',report)
    print('VERIFIED shadows',report['separation_mm'],report['nearest_frame'],
          report['samples'],report['boot_nodes'],flush=True)
    assert min(gaps) > 0., report['separation_mm']


def grip(stage,folder):
    """前半の短い運動に連動する手袋と旗竿を、評価済みポリゴンから照合。"""
    from movement06 import topology
    from touch06 import exact_bvh,remap
    sc = stage.sc
    layer = sc.view_layers[0]
    original = sc.frame_current
    tri = topology(stage.body.data)
    pole = exact_bvh(eva.raw(stage.flag.data),topology(stage.flag.data))
    watch = {}
    for side in ('Left','Right'):
        indices = stage.info[side]['ids']
        shell = remap(indices,tri,len(stage.body.data.vertices)).tolist()
        watch[side] = (indices,shell)
    states = []
    for frame in [*np.arange(63*8,96*8+1)/8,98.,112.,124.,136.,143.,151.]:
        sc.frame_set(int(frame),subframe=frame%1)
        current = stage.body.evaluated_get(layer.depsgraph)
        placed = eva.located(current.data,current.matrix_world)/S
        post = np.asarray(stage.flag.matrix_world)[:3,3]/S
        item = dict(frame=float(frame))
        for side,(indices,shell) in watch.items():
            glove = placed[indices]-post
            nearest = np.argpartition(np.linalg.norm(glove[:,:2],axis=1),24)[:24]
            gap = min(pole.find_nearest(p)[3] for p in glove[nearest].tolist())
            overlap = exact_bvh(glove,shell).overlap(pole)
            item[side] = dict(gap_mm=float(1000*gap),intersections=len(overlap))
        states.append(item)
    sc.frame_set(original)
    result = {}
    for side in watch:
        gaps = [a[side]['gap_mm'] for a in states]
        result[side] = dict(min_mm=min(gaps),max_mm=max(gaps),
                            overlap_max=max(a[side]['intersections'] for a in states))
    seal(folder/'gloves.json',dict(summary=result,frames=states))
    print('VERIFIED gloves',result,flush=True)
