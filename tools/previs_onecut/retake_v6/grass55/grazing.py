"""谷の西・南の野と北斜面に、草原と同じ五種を同じ風で続ける。"""
from hashlib import sha256
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

import nanokit
from v4.s02_grass import _coverage
from v4.s02_terrain import stage

FLOOR = 'Serengeti basin • continuous eroded floor'
NAME = 'Grazing • '
SEED = 550328
RECEIVERS = ('Seed heads • side light receivers', 'Valley floor • early sun receivers')
SPECIES = ('Wet-hollow blades', 'Golden feather grass', 'Low grazed leaves',
           'Burred red oat grass', 'Old straw')


def ease(t):
    u = np.clip(t, 0., 1.)
    return u*u*(3.-2.*u)


def scatter(tree, lod):
    rng = np.random.default_rng(SEED+lod)
    # 候補数/m² は s02_grass.grassland の二層に合わせる。座標は stage 前。
    if lod:
        bounds, rate, stretch = ((-140., -102.), (-7., 82.)), 97000/(87*109), 1.06
    else:
        bounds, rate, stretch = ((-10., 28.), (18., 48.)), 109000/(44*46), 1.
    n = round(np.prod(np.subtract(bounds[1], bounds[0]))*rate)
    x, y = rng.uniform(*bounds, (n, 2)).T
    if lod:
        edge = np.maximum(-49-x, -26-y)
        mask = (edge >= 0)*ease((82-y)/24)*ease((-7-x)/20)
        reach = 67+10*np.sin(.093*x+.076*y)+6*np.cos(.23*y-.17*x)
        # 外縁が矩形の角を写さないよう、南西では両方の勾配を掛ける。
        fade = ease(1-(-49-x)/reach)*ease(1-(-26-y)/(.87*reach))
    else:
        mask = ease((x+10)/5)*ease((18-x)/7)
        fade = ease(1-(y-28)/(15+3*np.sin(.42*x)))
    # v3.fields の遠距離間引きに従う。葉の少ない外側は丈と幅も先に落とす。
    d = np.hypot(x, y)
    spread = np.clip((d-43)/145, 0., 1.)
    chance = mask*fade/(1+spread*(3+4*spread))
    use = rng.random(n) < chance
    x, y, fade, d = (v[use] for v in (x, y, fade*mask, d))
    drift, shade = np.asarray([_coverage(a, b) for a, b in zip(x, y)]).T
    radius = np.hypot(.86*x, .85*(y-3.2))
    density = (.84-.25*ease((radius-51)/29)) if lod else np.full_like(x, .35)
    keep = rng.random(len(x)) < density*(.83+.18*drift)
    x, y, fade, drift, shade, d = (v[keep] for v in (x, y, fade, drift, shade, d))
    count = len(x)
    species = np.clip(((rng.random(count)+.36*shade)*5).astype(int), 0, 4)
    scale = rng.uniform(.65, 1.39, count)*stretch
    border = np.clip((d-39)/61, 0., 1.)
    width = np.minimum(scale*(.84+.20*drift), 1.63-.31*border)*(.42+.58*fade)
    height = np.minimum(scale*(.83+.63*drift+.30*shade), 1.34-.21*border)*(.26+.74*fade)
    size = np.column_stack((width, width, height))
    yaw = np.column_stack((.039*np.sin(.32*x+.16*y), .11*drift,
                           -1.37+.59*drift+rng.uniform(-.52, .52, count)))
    # 起伏は撮影用の三角面から拾う。元の区画と同じく株の中心を9mm埋める。
    points = np.asarray([tree.ray_cast(stage(a, b, 48.), (0., 0., -1.))[0]
                         for a, b in zip(x, y)], 'f')
    points[:, 2] -= .009
    return species, points, size.astype('f'), yaw.astype('f')


def plant(scene, source, name, points, size, yaw):
    # 新しい区画だけに属性名の変換をかける。元のノード群を直接参照し、
    # 旧時計・第3章の Continued wind・材質の変化をそっくり引き継ぐ。
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set('co', points.ravel())
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = source.parent
    scene.collection.objects.link(obj)
    # v3.hunt.link_meadow と同じ二つの受光先に、新設した株だけを加える。
    for receiver in RECEIVERS:
        members = bpy.data.collections[receiver].objects
        assert source.name in members
        members.link(obj)
    group = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    for io in ('INPUT', 'OUTPUT'):
        group.interface.new_socket(name='Geometry', in_out=io, socket_type='NodeSocketGeometry')
    new, link = group.nodes.new, group.links.new
    stream = new('NodeGroupInput').outputs[0]
    for dest, values in [('tuft_size', size), ('tuft_anim', yaw)]:
        key = 'grazing_'+dest
        mesh.attributes.new(key, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', values.ravel())
        read = new('GeometryNodeInputNamedAttribute')
        read.data_type = 'FLOAT_VECTOR'
        read.inputs['Name'].default_value = key
        write = new('GeometryNodeStoreNamedAttribute')
        write.data_type, write.domain = 'FLOAT_VECTOR', 'POINT'
        write.inputs['Name'].default_value = dest
        link(stream, write.inputs['Geometry'])
        link(read.outputs['Attribute'], write.inputs['Value'])
        stream = write.outputs[0]
    field = new('GeometryNodeGroup')
    field.node_tree = source.modifiers['Natural grass scatter'].node_group
    link(stream, field.inputs[0])
    link(field.outputs[0], new('NodeGroupOutput').inputs[0])
    obj.modifiers.new('Grazing', 'NODES').node_group = group
    return field.node_tree


def install(scene, chapter):
    assert chapter in (2, 3) and not any(o.name.startswith(NAME) for o in scene.objects)
    kit = nanokit.enable()
    import craft
    floor = scene.objects[FLOOR]
    mesh = floor.data
    points = np.empty((len(mesh.vertices), 3), 'f')
    mesh.vertices.foreach_get('co', points.ravel())
    triangles = np.empty((len(mesh.loop_triangles), 3), 'i')
    mesh.loop_triangles.foreach_get('vertices', triangles.ravel())
    local = np.linalg.norm(points[:, :2], axis=1) < 180
    tree = BVHTree.FromPolygons(points, triangles[local[triangles].any(1)], all_triangles=True)
    report = dict(script=sha256(Path(__file__).read_bytes()).hexdigest(), seed=SEED,
                  craft=kit['craft.py'], receivers=list(RECEIVERS), phase_offset=0, counts={})
    fingerprint = sha256()
    for lod in (1, 0):
        species, coords, size, yaw = scatter(tree, lod)
        for array in (species, coords, size, yaw):
            fingerprint.update(array.tobytes())
        report['far' if lod else 'flank'] = len(coords)
        for i, cultivar in enumerate(SPECIES):
            source = scene.objects[f'{cultivar} • field layer {lod}']
            name = f'{NAME}{lod} {cultivar}'
            selected = species == i
            field = plant(scene, source, name, coords[selected], size[selected], yaw[selected])
            # 第3章の槍の衝撃は同じ群の別ノード Value.001 にキーフレームを持つ。
            # 風の基準は共有群の Value 出力だけ。追加領域に槍の押圧は設定しない。
            target = field.nodes['Value'].outputs[0].path_from_id('default_value')
            clocks = [f for f in craft.curves(field) if f.data_path == target]
            assert len(clocks) == 1, (target, [f.data_path for f in craft.curves(field)])
            report['counts'][name] = int(selected.sum())
    return dict(report, positions=fingerprint.hexdigest())
