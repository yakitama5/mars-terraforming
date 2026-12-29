"""左前柱の赤い段差。既存の亜鉛頭を包む座金と六角頭を塔の座標系で作る。"""
from math import cos, sin, tau
import bpy
from mathutils import Vector
from materials import material, Shader

# scene05/structure.fittings の外面番号。裏にも同じ列があるので表面を指定。
# 各段の残りの一対は銀色の肩板上にあり、既存の仕上げを残す。
ROWS = ((1645,1685,1693), (1633,1701,1709), (1729,1785,1793),
        (13453,13493,13501), (13441,13509,13517), (13537,13593,13601))


def forged(name, rgb, gloss, metal):
    m,s,out = material('LUT | '+name)
    p = s.node('BsdfPrincipled')
    geo = s.node('NewGeometry').outputs
    xyz = s.node('TexCoord').outputs['Object']
    wear = s.noise(xyz, 10., 2, .61)
    light = s.range(geo['Random Per Island'], .08, .92, .62, 1.13)
    color = s.scale(rgb, s.mul(light, s.range(wear, .30, .70, .75, 1.17)))
    ao = s.node('AmbientOcclusion', samples=4, only_local=True)
    s.set(ao, Distance=.105)
    s.set(p, Base_Color=s.scale(color, s.range(ao.outputs['AO'], .06, .96, .32, 1.)),
          Roughness=s.range(wear, .26, .72, gloss-.07, gloss+.10), Metallic=metal)
    s.out(out, 'Surface', p.outputs[0])
    return m


def enamel(shot, old, pair):
    """元の退色・反射を受け継ぎ、座の下の暗部と下方に垂れる酸化跡を足す。"""
    m = old.copy()
    m.name = 'LUT | red footing'
    s = Shader(m.node_tree)
    p = next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    shot.rim_finish.append(next(n.outputs[0] for n in s.tree.nodes if n.label=='I26b | finish'))
    xyz = s.node('TexCoord').outputs['Object']
    d = [s.vec('SUBTRACT', xyz, tuple(q)) for q in pair]
    length = [s.vec('DOT_PRODUCT', v, v) for v in d]
    v = s.mix(s.calc('LESS_THAN', length[1], length[0]), *d)
    radial = s.calc('MINIMUM', *length)
    z = s.node('SeparateXYZ', v).outputs[2]
    streak = s.noise(s.vec('MULTIPLY', xyz, (1.,1.,.18)), 7., 3, .59)
    runoff = s.mul(s.range(z, -.07, -.19), s.range(radial, .028, .195, 1., 0.))
    oxide = s.mul(runoff, s.range(streak, .31, .64, .09, .71))
    contact = s.range(radial, .021, .048, .21, 1.)
    ao = s.node('AmbientOcclusion', samples=5)
    s.set(ao, Distance=.21)
    stock = p.inputs['Base Color'].links[0].from_socket
    fade = s.range(streak, .28, .70, .76, 1.19)
    paint = s.mix(oxide, s.scale(stock, fade), (.066,.027,.012))
    bevel = p.inputs['Normal'].links[0].from_socket
    rim = s.vec('DOT_PRODUCT', s.node('NewGeometry').outputs['True Normal'], bevel)
    paint = s.mix(s.range(rim, .86, .997, .66, 0.), paint, (.321,.215,.142))
    shade = s.mul(contact, s.range(ao.outputs['AO'], .16, .93, .41, 1.))
    s.set(p, Base_Color=s.scale(paint, shade))
    return m


def build(shot):
    plates, morph = shot.structural
    me = plates.data
    assert morph.value < .001
    points, faces, slots, centers = [], [], [], []

    def turn(n, phase, rings, lid):
        start = len(points)
        for j,(height,radius,finish) in enumerate(rings):
            for i in range(n):
                a = phase+tau*i/n
                points.append(q+normal*height+(u*cos(a)+v*sin(a))*radius)
            if j:
                k = start+(j-1)*n
                for i in range(n):
                    a,b = k+i,k+(i+1)%n
                    faces.append((a,b,b+n,a+n))
                    slots.append(finish)
        faces.extend((tuple(reversed(range(start,start+n))),tuple(range(len(points)-n,len(points)))))
        slots.extend((0,lid))

    for plate, a, b in ROWS:
        base = me.polygons[plate]
        assert base.material_index==1 and len(base.vertices)==4
        pair = []
        for idx in (a,b):
            head = me.polygons[idx]
            normal = base.normal.copy()
            assert len(head.vertices)==6 and head.material_index==3 and normal.dot(head.normal)>.999
            depth = (head.center-base.center).dot(normal)
            assert .022<depth<.070
            q = head.center-normal*depth
            pair.append(q)
            u = normal.cross(Vector((0.,0.,1.))).normalized()
            v = normal.cross(u)
            # 鋼板からの突出。座金の下と頭の根元は母材にわずかに差し込む。
            turn(24,0.,[(-.004,.142,0),(.016,.153,0),(.029,.153,1),(.040,.138,2)],1)
            turn(6,(idx*.411)%tau,[(.038,.120,0),(.121,.120,3),(.145,.095,4)],5)
            centers.append(tuple(q+normal*.145))
        assert .568<(pair[1]-pair[0]).length<.573
        coat = enamel(shot, me.materials[1], pair)
        me.materials.append(coat)
        base.material_index = len(me.materials)-1

    mesh = bpy.data.meshes.new('LUT | foreleg washers and heads')
    mesh.from_pydata(points, [], faces)
    for spec in [('Seat',(.038,.023,.015),.61,.28), ('Oxide',(.109,.074,.047),.50,.45),
                 ('Washer lip',(.262,.231,.189),.33,.72), ('Flats',(.135,.109,.086),.40,.64),
                 ('Wrench wear',(.421,.369,.295),.30,.75), ('Crown',(.273,.239,.199),.42,.59)]:
        mesh.materials.append(forged(*spec))
    mesh.polygons.foreach_set('material_index', slots)
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    obj.parent = plates
    shot.sc.collection.objects.link(obj)
    for collection in {lamp.light_linking.receiver_collection for lamp in shot.crossfeed+shot.rim_lights}:
        assert plates.name in collection.objects
        collection.objects.link(obj)
    shot.dawn.update()
    return dict(object=obj.name,heads=len(centers),faces=len(faces),local_centers=centers)
