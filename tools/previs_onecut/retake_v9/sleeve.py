"""06。革張りの外筒を光軸と受け台に合わせる。FBX原本の頂点・UVと埋め込み画像を利用。"""
import math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import hull
import stage as s
from clock9 import ASSETS, check, sha

FBX = ASSETS/"tripo_blender/voyage_occhiale_sleeve_8k.fbx"
DIGEST = "a88449e63db319e7ec0996bae27d27f7a3d793d8d634b89e0cb4e7110adce5b2"


TAPER = .0128
SADDLES = (.184,.684)


def radius(z):
    return .0239+TAPER*(z-.069)


def contact(z):
    # 木口は前後12mm。傾きでずれる6mmを加えた両側19mmは滑らかな接触面。
    d = np.minimum(abs(z-SADDLES[0]),abs(z-SADDLES[1]))
    t = np.clip((d-.019)/.012,0.,1.)
    return t*t*(3.-2.*t)


def prepare(mesh):
    # Tripo の −X 側が細い。筒の内外を分離せず、半径と傾きだけを調整する。
    co = hull.points(mesh).astype("d")
    x,y,h = co.T
    h -= .04268
    y -= .00017
    r = np.hypot(y,h)
    t = (x-x.min())/np.ptp(x)
    z = .084+.771*t
    check(float(r.min())>.019, "光路を塞ぐ頂点")
    bore = .03265+.00944*t
    depth = np.maximum(bore-r,0.)
    # 内側の段差を残し、外側だけを二本の受けの寸法に合わせる。
    offset = np.tanh((r-bore)*670.)*.000126
    offset -= .67*np.maximum(depth-.00254,0.)
    # 帯の下を均してから新しい継ぎ輪をかしめる。内面と二つの木口には触れない。
    around = np.clip((np.abs(z-.468)-.067)/.033,.0,1.)
    offset *= np.where(depth<.0025,around*around*(3.-2.*around),1.)
    outer = radius(z)+offset*np.where(depth<.0025,contact(z),1.)
    co = np.column_stack((y*outer/r,h*outer/r,z)).astype("f")
    data=mesh.data
    data.vertices.foreach_set('co',co.ravel())
    if data.attributes.get('custom_normal'):
        data.attributes.remove(data.attributes['custom_normal'])
    data.update()
    data.shade_smooth()
    # 光路を実メッシュに対し検査。中心と、その周りの直径29mmの円周を使用。
    tree = BVHTree.FromPolygons(co.tolist(),[list(p.vertices) for p in data.polygons],all_triangles=True)
    for a in range(-1,32):
        theta = a*math.tau/32.
        rad = .0145 if a>=0 else 0.
        origin = Vector((rad*math.cos(theta),rad*math.sin(theta),0.))
        check(tree.ray_cast(origin,Vector((0.,0.,1.)))[0] is None,"筒の内壁")
    return dict(vertices=len(co),faces=len(data.polygons),rays=33,
                inner_mm=float(np.min(outer)*1000.), length_mm=float(1000.*np.ptp(z)))


def finish(mat):
    bs = next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    def source(port):
        return bs.inputs[port].links[0].from_socket
    # 植物なめしの革。生成時の反射の残りを抑え、窓とランプの色で染め直す。
    base = source("Base Color")
    rough = source("Roughness")
    normal = source("Normal")
    tex = s.node(mat,"TexCoord").outputs['Object']
    # 原皮上の古い斜めの箔は胴継ぎのちょうど下に来る。囲いの幅で一度革を染め直す。
    z = s.channel(mat,"SeparateXYZ",tex,port=2)
    region = s.ramp(mat,z,[(.36,(.0,)*3),(.401,(1.,)*3),(.532,(1.,)*3),(.602,(.0,)*3)])
    grain = s.noise(mat,tex,26.,6.,.68,.42)
    plain = s.ramp(mat,grain,[(.237,(.011,.0037,.0019)),(.427,(.062,.0169,.0081)),
                               (.541,(.103,.031,.014)),(.677,(.128,.049,.022)),(.853,(.18,.067,.031))])
    def recolor(a,b):
        return s.vec(mat,"ADD",a,s.vec(mat,"MULTIPLY",region,s.vec(mat,"SUBTRACT",b,a)))
    base = recolor(base,plain)
    rough = recolor(rough,(.501,)*3)
    normal = recolor(normal,s.node(mat,"NewGeometry").outputs["Normal"])
    s.feed(mat,bs,"Metallic",.0)
    spots = s.noise(mat,tex,62.,5.,.64,.242)
    wear = s.ramp(mat,spots,[(.167,(.213,.187,.139)),(.376,(.569,.502,.417)),
                             (.52,(.829,.768,.644)),(.62,(1.034,1.137,1.274)),(.781,(1.534,1.85,1.914))])
    # 筒に沿う引き伸ばしを抑える。巻いた革の端はわずかに厚く、縁に沿って細く沈む。
    def mad(v, mul, add):
        return s.mathnode(mat,"MULTIPLY_ADD",v,mul,add)

    def value(n, knots):
        return s.ramp(mat,n,[(v,(r,)*3) for v,r in knots])

    def mul(a,b):
        return s.vec(mat,"MULTIPLY",a,b)

    marks = s.noise(mat,tex,116.,3.7,.56,.27)
    curl = s.noise(mat,tex,23.,4.,.521,.31)
    wrinkle = s.noise(mat,mul(tex,(.93,1.,2.4)),71.,4.24,.582,.519)
    # ひと巻きごとに隙間を少し変え、革を引いた方向へ細い筋を流す。
    wound = mad(z,27.8,mad(curl,.219,mad(marks,.055,.18)))
    step = s.mathnode(mat,"FRACT",wound)
    seam = value(step,[(0.,.04),(.036,.032),(.068,.86),(.127,.3),(.824,.32),
                       (.94,.54),(.974,.89),(.997,.043),(1.,.04)])
    edge = value(step,[(0.,.21),(.032,.38),(.057,1.49),(.081,1.4),(.214,.862),(.311,1.),
                       (.866,1.08),(.956,1.43),(.979,.81),(1.,.21)])
    warp = s.noise(mat,tex,182.,3.,.61,.326)
    bent = s.vec(mat,"ADD",tex,mul(warp,(.00192,.0023,.0016)))
    grain = s.grain_cell(mat,bent,264.)
    pores = s.grain_cell(mat,bent,663.)
    nap = value(grain,[(0.,.41),(.041,.48),(.119,1.),(.227,1.26),(.381,1.34)])
    pebble = value(pores,[(0.,.54),(.022,.59),(.073,.96),(.183,1.16),(.29,1.25)])
    fractured = value(wrinkle,[(.19,.47),(.37,.61),(.457,.76),(.586,1.06),(.738,1.42)])
    relief = mul(edge,mul(nap,mul(pebble,fractured)))
    # 8Kの染めむらと色抜けを生かし、背の照りと押し潰れたしぼの光沢を分ける。
    dye = mul(mul(base,wear),(.495,.809,.889))
    s.feed(mat,bs,"Base Color",mul(dye,relief))
    polish = mad(relief,-.084,mad(wrinkle,-.175,.287))
    s.feed(mat,bs,"Roughness",mad(rough,.491,polish))
    s.feed(mat,bs,"Specular IOR Level",.449)
    s.feed(mat,bs,"Coat Weight",.216)
    s.feed(mat,bs,"Coat Roughness",mad(rough,.26,.144))
    bump = s.node(mat,"Bump")
    detail = mad(seam,1.53,mad(wrinkle,.886,mad(pebble,.196,mad(nap,.522,mad(marks,.328,.0)))))
    s.feed(mat,bump,"Height",detail)
    s.feed(mat,bump,"Distance",.000946)
    s.feed(mat,bump,"Strength",.871)
    s.feed(mat,bump,"Normal",normal)
    s.feed(mat,bs,"Normal",bump.outputs[0])


def install(parent):
    mesh = hull.model(FBX,DIGEST,"Workshop • bound tube")
    record=prepare(mesh)
    images = {n.image.name:list(n.image.size) for m in mesh.data.materials for n in m.node_tree.nodes
              if n.type=='TEX_IMAGE' and n.image and n.image.packed_file}
    check(sorted(images.values())==[[4096,4096]]*3+[[8192,8192]],"Tripo 埋め込み画像")
    for mat in mesh.data.materials:
        finish(mat)
    group = bpy.data.collections.new("Occhiale • embossed calf")
    for owner in list(mesh.users_collection):
        owner.objects.unlink(mesh)
    group.objects.link(mesh)
    unit = s.obj("Sleeve • binding", None, parent)
    unit.instance_type='COLLECTION'
    unit.instance_collection=group
    record.update(images=images,sha256=sha(FBX),name=FBX.name)
    return record
