"""右舷計器の前にある斜面だけを低反射材と丸めた折り返しにする。"""
import numpy as np


def chart(points):
    # 原板の船体座標。斜面上の下り・前方・法線方向の順。
    x,y,z=points.T
    return np.column_stack((.785*x-.620*z,y-16.84,.620*x+.785*z-.556))


def finish(ship):
    from materials import Shader
    from base06 import S
    from laminate07 import local
    ob=next(o for o in ship.items['cockpit_hull'].children_recursive if o.type=='MESH')
    mesh=ob.data
    uvw=chart(local(ob,ship.root))
    # 座標は各頂点に固定。面の途中でも実際の距離に従ってマスクを補間する。
    tag='Starboard | glare shield'
    attr=mesh.attributes.new(tag,'FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',uvw.astype('f').ravel())
    tree=ob.active_material.node_tree
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    s=Shader(tree)
    def source(k):return bs.inputs[k].links[0].from_socket
    u,v,h=s.node('SeparateXYZ',s.node('Attribute',attribute_name=attr.name).outputs['Vector']).outputs
    def mag(x):return s.calc('ABSOLUTE',x)
    def interval(x,a,b,c,d):return s.mul(s.range(x,a,b),s.range(x,d,c))
    mask=interval(u,-.032,.002,.223,.282)
    mask=s.mul(mask,interval(v,-.178,-.133,.224,.272))
    mask=s.mul(mask,s.range(mag(h),.023,.009))
    # 跡を一周させず、上端から側面に巻き込んでいく。下部は窓の下へ続く。
    side=mag(s.add(v,-.041))
    drop=s.mul(.055,s.range(side,.115,.226))
    inset=s.add(s.add(u,-.041),s.mul(-1.,drop))
    skin=s.range(inset,-.006,.012)
    rim=s.range(mag(s.add(inset,.006)),.010,.001)
    seam=s.range(mag(s.add(inset,-.003)),.006,.001)
    # 元の粒と傷を生かし、暖色を受ける上の縁と光を吸収する下の面で粗さを変える。
    pigment=s.mix(skin,(.93,.976,1.),(.288,.419,.528))
    pigment=s.scale(pigment,s.add(1.,s.mul(-.51,seam)))
    color=source('Base Color')
    s.out(bs,'Base Color',s.mix(mask,color,pigment,'MULTIPLY'))
    for key,lo,hi in [('Roughness',.46,.749),('Metallic',.053,.018),('Coat Weight',.026,.003)]:
        s.out(bs,key,s.mix(mask,source(key),s.mix(skin,lo,hi)))
    # 厚さ約2mmの折り返し。物体の輪郭と影を変えず、元の法線に局所的な起伏を重ねる。
    bump=s.node('Bump')
    profile=s.add(s.mul(.56,rim),s.add(s.mul(-.63,skin),s.mul(-.31,seam)))
    normal=source('Normal')
    s.set(bump,Height=profile,Normal=normal,Strength=.86,Distance=.0021*S)
    delta=s.vec('SUBTRACT',bump.outputs['Normal'],normal)
    s.out(bs,'Normal',s.plus(normal,s.scale(delta,mask)))
    return dict(surface=ob.name,material=ob.active_material.name,attribute=attr.name,thickness_m=.0021)
