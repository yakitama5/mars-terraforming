"""作図の上面は原板のまま、台紙と小口を机まで組む。寸法は m。"""
import bpy
import bmesh
from mathutils import Vector
import numpy as np
from materials import material


def edge_finish(name, dark, light):
    mat, s, out = material(name)
    p = s.node('BsdfPrincipled')
    s.out(out, 'Surface', p.outputs[0])
    # 裁断した繊維は紙面と平行。版のUVや室内の回転に依存させない。
    xyz = s.node('TexCoord').outputs['Object']
    grain = s.noise(s.vec('MULTIPLY', xyz, (1., 1., 10.)), 820., 3., .57)
    pulp = s.noise(xyz, 192., 2., .62)
    value = s.add(s.mul(.74, grain), s.mul(.26, pulp))
    bump = s.set(s.node('Bump'), Height=grain, Strength=.175, Distance=.000038)
    s.set(p, Base_Color=s.mix(s.range(value, .28, .73), dark, light),
          Normal=bump.outputs[0], Roughness=s.range(value, .23, .78, .91, .79),
          Specular_IOR_Level=.115)
    return mat


def thicken(obj, bottom, stock, core):
    mesh = obj.data
    assert len(mesh.polygons) == 1 and mesh.users == 1
    bm = bmesh.new()
    bm.from_mesh(mesh)
    face, = bm.faces
    assert face.normal.z > .99
    ring = list(face.verts)
    mesh.materials.append(stock)
    mesh.materials.append(core)
    # 表紙、芯材、裏打ち。表の4ループと材質はそのままにする。
    depth = bottom - obj.location.z
    for z, index in ((-.00023, 1), (depth + .00016, 2), (depth, 1)):
        lower = [bm.verts.new((v.co.x, v.co.y, z)) for v in ring]
        for i in range(len(ring)):
            bm.faces.new((ring[i-1], lower[i-1], lower[i], ring[i])).material_index = index
        ring = lower
    bm.faces.new(ring[::-1]).material_index = 1
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def corners(obj):
    pts = np.array([tuple(obj.matrix_basis @ v.co)[:2] for v in obj.data.vertices])
    order = np.argsort(np.arctan2(*(pts - pts.mean(0)).T[::-1]))
    return pts[order]


def mortise(plan, orbit):
    # 製図板は室内軸に平行。斜めの軌道図が右辺と奥辺を各2回横切る。
    a, b, c, d = plan
    # 室内原点がワールドから約94m離れるため、float32の丸め1単位を逃がす。
    # 直線の継ぎ目には裁断余裕を9μm取る。図面と軌道図の外形は不変。
    shift = orbit - np.roll(orbit, 1, axis=0)
    shift /= np.linalg.norm(shift, axis=1)[:,None]
    e, f, g, h = orbit + .000009*(shift - np.roll(shift, -1, axis=0))
    assert np.max(np.abs([a[1]-b[1], b[0]-c[0], c[1]-d[1], d[0]-a[0]])) < 1e-6
    def cut(p, q, axis):
        t = (c[axis]-p[axis]) / (q[axis]-p[axis])
        assert 0 < t < 1
        return p + t*(q-p)
    u, v = cut(e, f, 0), cut(h, g, 0)
    w, x = cut(h, g, 1), cut(e, h, 1)
    assert b[1] < u[1] < v[1] < c[1] and d[0] < x[0] < w[0] < c[0]
    return [a, b, u, e, x, d], [v, c, w]


def backing(plan, name, polygon, base, cap, mat):
    # 切り欠きの先で残る奥の小三角も支持する。天板側と上面の法線を分ける。
    inv = plan.matrix_basis.inverted()
    pts = [inv @ Vector((x, y, z)) for z in (base, cap) for x, y in polygon]
    n = len(polygon)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(pts, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    board = bpy.data.objects.new(name, mesh)
    board.parent = plan
    for col in plan.users_collection:
        col.objects.link(board)
    return board


def mount(shot):
    if hasattr(shot, 'vellum'):
        return
    objs = shot.sc.objects
    plan, orbit, desk = [objs['WS_'+n] for n in ('Blueprint_Sheet', 'Orbit_SketchSheet', 'Desk_Top')]
    assert plan.parent == orbit.parent == desk.parent
    base = max((desk.matrix_basis @ v.co).z for v in desk.data.vertices)
    cap = orbit.location.z
    assert abs(cap-base-.0012) < 1e-6 and abs(plan.location.z-cap-.0013) < 1e-6
    shapes = mortise(corners(plan), corners(orbit))
    stock = edge_finish('Linen rag', (.52,.389,.23), (.86,.753,.546))
    core = edge_finish('Bristol core', (.37,.257,.137), (.758,.596,.357))
    kraft = edge_finish('Pressboard', (.202,.112,.051), (.50,.338,.18))
    thicken(plan, cap, stock, core)
    # ワールドZで同一の天板頂点に着地するように、下端のみ量子化を補正。
    ground = max((desk.matrix_world @ v.co).z for v in desk.data.vertices)
    thicken(orbit, orbit.location.z + ground - orbit.matrix_world.translation.z, stock, core)
    shot.vellum = [backing(plan, 'WS_Pressboard_'+key, poly, base, cap, kraft)
                   for key, poly in zip(('Main','Corner'), shapes)]
    shot.office.update()
