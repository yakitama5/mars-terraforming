"""第2・3章。谷の二つの植生区画から斜面へ続く短い葉の房。"""
from hashlib import sha256
from pathlib import Path
from math import cos, sin, radians, pi

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

import nanokit
from materials import Shader

FLOOR = 'Serengeti basin • continuous eroded floor'
NAME = 'Hummocks • grazed valley margins'
SEED = 480315
C, S = cos(radians(40.5)), sin(radians(40.5))


def ease(t):
    a = np.clip(t, 0, 1)
    return a*a*(3-2*a)


def patches(rng, x, y, size):
    # 間隔と向きの異なる株の疎密を値ノイズで作る。
    grid = rng.uniform(-1, 1, (256, 256))
    u, v = (x+.37*y)/size, (y-.43*x)/size
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = ease(u-i), ease(v-j)
    return ((1-a)*((1-b)*grid[i, j]+b*grid[i, j+1])
            + a*((1-b)*grid[i+1, j]+b*grid[i+1, j+1]))


def beds(rng, flank):
    # v4/s02_grass.py の stage() 前の座標。遠い L1 の西・南端と L0 の北端。
    if flank:
        x, y = rng.uniform((-9, 28), (13, 38), (7750, 2)).T
        edge = y-28
        mask = ease((x+9)/4)*ease((13-x)/5)
        length, base, width = 7., .46, .028
    else:
        x, y = rng.uniform((-105, -72), (-10, 70), (91000, 2)).T
        edge = np.maximum(-49-x, -26-y)
        mask = (edge >= 0)*ease((70-y)/19)*ease((-10-x)/13)
        length, base, width = 36., .63, .065
    large = patches(rng, x, y, length*.43)
    small = patches(rng, x, y, length*.105)
    spread = ease(1-edge/(length*(1+.39*large)))
    keep = rng.random(len(x)) < mask*spread*np.clip(.68+.39*large+.47*small, .13, 1.)
    height = base*(.52+.48*spread)*(1+.19*small+.23*large)*rng.uniform(.67, 1.29, len(x))
    roots = np.column_stack((C*x+S*y, C*y-S*x))
    return roots[keep], height[keep], np.full(keep.sum(), width)


def carpet(floor):
    rng = np.random.default_rng(SEED)
    far, flank = beds(rng, False), beds(rng, True)
    xy, h, w = [np.concatenate(pair) for pair in zip(far, flank)]
    # 高さ関数の再評価では谷の粗い面から浮く。撮影用の三角面に直接落とす。
    mesh = floor.data
    points = np.empty((len(mesh.vertices), 3), 'f')
    mesh.vertices.foreach_get('co', points.ravel())
    triangles = np.empty((len(mesh.loop_triangles), 3), 'i')
    mesh.loop_triangles.foreach_get('vertices', triangles.ravel())
    local = np.linalg.norm(points[:, :2], axis=1) < 140
    tree = BVHTree.FromPolygons(points, triangles[local[triangles].any(1)], all_triangles=True)
    # 一つの葉面は数本分の束。二節を曲げ、穂のない先端に向けて絞る。
    count = 11
    angle = np.repeat(rng.uniform(0, 2*pi, len(h)), count)
    angle += np.tile(2.399963*np.arange(count), len(h))+rng.uniform(-.22, .22, len(angle))
    n = len(angle)
    length = np.repeat(h, count)*rng.uniform(.44, 1.10, n)
    radial = np.column_stack((np.cos(angle), np.sin(angle)))
    root = np.repeat(xy, count, axis=0)+radial*rng.uniform(.009, .081, (n, 1))
    width = np.repeat(w, count)*rng.uniform(.62, 1.21, n)
    tilt = angle+rng.uniform(-.55, .55, n)
    perpendicular = np.column_stack((-np.sin(tilt), np.cos(tilt)))
    arch = rng.uniform(.21, .96, n)
    t = np.array([0., .53, 1.])[None, :]
    d = (length*arch)[:, None]*t*(.55+.45*t)
    shift = (length*rng.uniform(.09, .34, n))[:, None]*t**2
    middle = root[:, None, :]+radial[:, None, :]*d[:, :, None]+shift[:, :, None]*[.83, .44]
    across = width[:, None]*[.46, .50, .035]
    v = np.empty((n, 3, 2, 3), 'f')
    v[:, :, :, :2] = (middle[:, :, None, :]
                       + perpendicular[:, None, None, :]*across[:, :, None, None]*np.array([-1., 1.])[None, None, :, None])
    z = np.array([tree.ray_cast((x, y, 15.), (0., 0., -1.))[0].z
                  for x, y in v[:, 0, :, :2].reshape(-1, 2)]).reshape(n, 2)
    v[:, :, :, 2] = z[:, None, :]-.012+(length[:, None]*t*(1-.36*arch[:, None]*t**2))[:, :, None]
    return v, len(far[0]), len(flank[0]), length, count


def material():
    import craft
    mat = bpy.data.materials.new(NAME)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    s = Shader(tree)
    growth = s.node('Attribute', attribute_name='leaf_growth').outputs['Fac']
    patch = craft._noise(tree, .34, 3.1, 48, rough=.62).outputs['Fac']
    tip = s.mix(s.range(patch, .25, .76), (.167, .147, .045), (.465, .283, .074))
    color = s.mix(growth, (.048, .034, .009), tip)
    reflecting = s.set(s.node('BsdfDiffuse'), Color=color, Roughness=.63)
    through = s.set(s.node('BsdfTranslucent'), Color=s.scale(color, 1.17))
    blend = s.node('MixShader', .39, reflecting.outputs[0], through.outputs[0])
    s.node('OutputMaterial', blend.outputs[0])
    return mat


def install(scene, chapter):
    assert chapter in (2, 3) and NAME not in scene.objects
    kit = nanokit.enable()
    floor = scene.objects[FLOOR]
    v, far, flank, length, count = carpet(floor)
    mesh = bpy.data.meshes.new(NAME)
    n = len(v)
    mesh.vertices.add(n*6)
    mesh.vertices.foreach_set('co', v.ravel())
    mesh.loops.add(n*8)
    mesh.polygons.add(n*2)
    quads = np.arange(n, dtype='i')[:, None]*6+np.array([0, 1, 3, 2, 2, 3, 5, 4], 'i')
    mesh.loops.foreach_set('vertex_index', quads.ravel())
    mesh.polygons.foreach_set('loop_start', np.arange(0, 8*n, 4, dtype='i'))
    mesh.polygons.foreach_set('use_smooth', np.ones(n*2, bool))
    mesh.update(calc_edges=True)
    attr = mesh.attributes.new('leaf_growth', 'FLOAT', 'POINT')
    attr.data.foreach_set('value', np.tile(np.array([0, 0, .63, .63, 1, 1], 'f'), n))
    mesh.materials.append(material())
    obj = bpy.data.objects.new(NAME, mesh)
    obj.parent = floor
    scene.collection.objects.link(obj)
    obj.visible_shadow = True
    obj.shape_key_add(name='Root')
    # 修正追走の F721 が従来の F753。旧追走と S3 は通しの 756+n。
    shift = 32 if chapter == 2 and 'Blade fold and depth' in scene.objects['Steppe 0'].data.attributes else 0
    phase = v[:, 0, 0, 0]*1.8+v[:, 0, 0, 1]*.86
    for i, p in enumerate((0., pi/2)):
        key = obj.shape_key_add(name='Wind '+str(i), from_mix=False)
        key.slider_min = -1.
        a = v.copy()
        swing = np.sin(phase+p)*length
        a[:, :, :, :2] += swing[:, None, None, None]*np.array([0., .28, 1.])[None, :, None, None]*[.12, .035]
        key.data.foreach_set('co', a.ravel())
        for f in range(544, 884, 2):
            key.value = .7*sin(f*.104+p)+.24*cos(f*.23-p)
            key.keyframe_insert('value', frame=f-shift)
    return dict(script=sha256(Path(__file__).read_bytes()).hexdigest(), craft=kit['craft.py'],
                seed=SEED, far=far, flank=flank, bundles=count, faces=n*2, phase_offset=shift,
                positions=sha256(v.tobytes()).hexdigest())
