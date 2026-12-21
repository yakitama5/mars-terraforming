"""火星接近。カメラの速度を積分し、機体の慣性運動を保つ。"""
from math import radians, sin, cos, tanh
import bpy
from mathutils import Matrix, Vector
import look

FPS = 30
COUNT = 360
SKY = (-17, 5, 24, .208)


def axis(az, el):
    a, e = radians(az), radians(el)
    return Vector((sin(a)*cos(e), cos(a)*cos(e), sin(e)))


def curve(t, start, length):
    u = min(max((t-start)/length, 0), 1)
    return u**3 * (10-15*u+6*u*u)


def coast(t, start, length):
    u = min(max((t-start)/length, 0), 1)
    return t - length*u**4*(2.5-3*u+u*u) - max(0, t-start-length)


def basis(forward, roll):
    right = forward.cross(Vector((0,0,1))).normalized()
    right = right*cos(roll) + right.cross(forward)*sin(roll)
    return right, right.cross(forward)


def key(o, f, **values):
    for name, val in values.items():
        if name == 'rotation_quaternion' and val.dot(o.rotation_quaternion) < 0:
            val.negate()
        setattr(o, name, val)
        o.keyframe_insert(name, frame=f)


def wing_mounts(root):
    scale = root.scale.x
    mat = bpy.data.materials['AUR_collar']
    for side, sign in [('L',-1),('R',1)]:
        for name in ('wing_aft_', 'nav_aft_'):
            bpy.data.objects[name+side].location.z += .603/scale
        for row,y,z,start,end in [('fwd',8.89,0,1.553,2.052),('aft',-4.96,.61,1.504,2.107)]:
            for part,x,width,h,d in [('mount',(start+end)/2,end-start,.265,.224),('band',end-.155,.066,.292,.251)]:
                bpy.ops.mesh.primitive_cube_add(size=1)
                obj = bpy.context.object
                obj.name = f'{part}_{side}_{row}'
                obj.parent = root
                obj.location = Vector((sign*x,y,z))/scale
                obj.data.transform(Matrix.Diagonal((width/scale,h/scale,d/scale,1)))
                obj.data.materials.append(mat)
                bevel = obj.modifiers.new('Machined edge','BEVEL')
                bevel.width, bevel.segments = .012, 3


def build(sc):
    obj = sc.objects
    cam, ship = sc.camera, obj['AURORA_ROOT']
    sc.frame_set(264)
    title = obj['title']
    title.animation_data_clear()
    title.scale *= .91
    title.visible_glossy = title.visible_diffuse = title.visible_shadow = False
    nt = title.data.materials[0].node_tree
    nt.animation_data_clear()
    alpha = next(n for n in nt.nodes if n.type=='VALUE').outputs[0]
    for frame in range(258,307):
        key(alpha,frame,default_value=curve((frame-1)/FPS,8.62,1.35))
    for name in ['ship_glint','title_shadow','title_glow']:
        obj[name].hide_render = obj[name].hide_viewport = True
    for owner in (sc, cam, cam.data, ship, obj['Cold_fill'], obj['Mars_bounce']):
        owner.animation_data_clear()
    wing_mounts(ship)
    open_bells(ship)
    for m in bpy.data.materials:
        if m.name.startswith(('tripo_mat','AUR_silver','AUR_thrust','AUR_collar')):
            look.weather(m)
    look.sky(sc, *SKY)
    sc.frame_end = COUNT
    # 鏡面の向きが揃う遠景で、スラスト板に細い反射を残す。
    plate = bpy.data.materials['AUR_thrust_plate']
    bs = next(n for n in plate.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = (.48,.4,.31,1)
    bs.inputs['Roughness'].default_value = .32
    sun = obj['Sun_Ship']
    sun.data.energy = 5.6
    sun.rotation_euler = (-axis(142, 49)).to_track_quat('-Z','Y').to_euler()
    obj['Cold_fill'].data.energy = 95000
    obj['Cold_fill'].data.size = 84
    obj['Cold_fill'].data.shape = 'RECTANGLE'
    obj['Cold_fill'].data.size_y = 27
    obj['Mars_bounce'].data.energy = 195000
    obj['Rim_ship'].data.energy = 2.85
    rim = obj['Rim_ship']
    rim.rotation_euler = (-axis(209,-6)).to_track_quat('-Z','Y').to_euler()
    for node in bpy.data.materials['MARS_surface'].node_tree.nodes:
        if node.type == 'MIX':
            node.inputs['Factor'].default_value = .43
        if node.type == 'NORMAL_MAP':
            node.inputs['Strength'].default_value = .34
        if node.type == 'HUE_SAT':
            node.inputs['Saturation'].default_value = .79
    for node in bpy.data.materials['MARS_atmo'].node_tree.nodes:
        if node.type=='EMISSION':
            node.inputs['Strength'].default_value = 1.25
            node.inputs['Color'].default_value = (1,.67,.49,1)
    sc.render.use_simplify = False
    direction = axis(46.8, 23)
    right, up = basis(direction, radians(-14))
    rotation = Matrix((right, direction, up)).transposed().to_quaternion()
    offset = -right*10.7-up*10
    v = direction*286
    track = v - axis(20, 14)*24
    for f in range(-10, COUNT+12):
        t = (f-1)/FPS
        pos = track*(coast(t, 4.45, 4.3)-6.6)
        p = offset + (t-2.7)*v + track*(2.7-6.6)
        pan = .5+.5*tanh((t-5.38)/1.92)
        tail = curve(t, .2, 5.8)
        aim = axis(-29+75*pan+14*tail, -8+32*pan+6*tail)
        r, u = basis(aim, radians(2*(1-pan)))
        key(cam, f, location=pos, rotation_quaternion=Matrix((r,u,-aim)).transposed().to_quaternion())
        key(cam.data, f, lens=28+8.5*curve(t,3.1,6.7))
        key(cam.data.dof, f, focus_distance=max(13, (p-pos).dot(aim)+10*(1-pan)), aperture_fstop=5.6+3*curve(t,3,4))
        key(ship, f, location=p, rotation_quaternion=rotation.copy())
        for name, delta in [('Cold_fill',axis(249,-12)*145),('Mars_bounce',axis(60,30)*300)]:
            key(obj[name], f, location=p+delta, rotation_quaternion=(-delta).to_track_quat('-Z','Y'))
        key(sc.view_settings, f, exposure=-8*(1-curve(t,0,.83))-.18)
    return ship


def open_bells(root):
    # 3基が共有する元の蓋面を内側へ絞る。原本のFBXには触れない。
    import numpy as np
    bell = next(o for o in bpy.data.objects['bell_0'].children_recursive if o.type=='MESH')
    mesh = bell.data
    transform = np.array(root.matrix_world.inverted() @ bell.matrix_world)
    p = np.empty((len(mesh.vertices),3),dtype='f')
    mesh.vertices.foreach_get('co',p.ravel())
    world = p @ transform[:3,:3].T + transform[:3,3]
    x, depth, z = (world-[0,-19.286,1.78]).T
    radius = np.hypot(x,z)
    import bmesh
    from math import tau
    from mathutils import Matrix
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    dead = [bm.verts[i] for i in np.flatnonzero((depth<1.51) & (radius<np.interp(depth,[0,.149,.61,1.05,1.5],[1.241,1.16,.99,.75,.34])))]
    bmesh.ops.delete(bm, geom=dead, context='VERTS')
    inv = Matrix(transform).inverted()
    # 元メッシュの内側に口縁からスロートまでの輪郭を継ぎ、微細な縦溝を刻む。
    for name, color, metal, rough in [
        ('Lip',(.47,.36,.26),.83,.27),('Liner',(.20,.133,.097),.65,.46),
        ('Carbon',(.013,.009,.008),.26,.6),('Hoop',(.33,.25,.19),.8,.31)]:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        for k,v in [('Base Color',(*color,1)),('Metallic',metal),('Roughness',rough)]:
            b.inputs[k].default_value = v
        look.weather(m)
        mesh.materials.append(m)
    n = 384
    last = []
    for r, y, slot in [(1.31,.08,1),(1.286,-.004,1),(1.256,-.028,1),(1.205,-.021,1),
                       (1.19,.004,1),(1.175,.044,4),(1.165,.078,4),(1.13,.182,2),
                       (1.096,.29,2),(1.085,.305,4),(1.084,.325,4),(.956,.622,2),
                       (.853,.845,2),(.826,.877,4),(.829,.896,4),(.654,1.142,2),
                       (.479,1.35,2),(.352,1.42,4),(.319,1.45,3),(.29,1.50,3),(.01,1.51,3)]:
        ring = []
        for j in range(n):
            a = j*tau/n
            rad = r + (.006*cos(96*a) if slot==2 else 0)
            ring.append(bm.verts.new(inv @ Vector((rad*cos(a),-19.286+y,1.78+rad*sin(a)))))
        if last:
            for j in range(n):
                face = bm.faces.new((last[j-1],last[j],ring[j],ring[j-1]))
                face.material_index = slot
                face.smooth = True
        last = ring
    bm.faces.new(last).material_index = 3
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
