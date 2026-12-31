"""同じ月面の立体原板に、対物側からの進入と上昇のカメラを追加する。"""
from math import cos,sin,radians
from mathutils import Quaternion
import bpy
import stage as s
import summit
from clock9 import smooth
from optics.impact import erode
from optics.refine import construction
from optics.path import route, FIRST, LAST


def build(sc, draft, picks):
    _, _ = construction(summit, sc, draft)
    erode(sc.objects["Terminator • eastern ridge"])
    cam = sc.camera
    sun,earth = (sc.objects[k] for k in ("Dawn","Earthshine"))
    for thing in (cam,cam.data,sun,sun.data,earth.data):
        thing.animation_data_clear()
    cam.data.type = 'PERSP'
    cam.data.clip_end = 1200000.
    cam.data.clip_start = 1.
    cam.rotation_mode = 'QUATERNION'
    sc.frame_start, sc.frame_end = FIRST,LAST
    sc.render.motion_blur_shutter = .142
    sc.cycles.use_denoising = False
    material = sc.objects["Terminator • eastern ridge"].data.materials[0]
    material.node_tree.animation_data_clear()
    opal=ground_detail(material)
    glow = material.node_tree.nodes.get("Principled BSDF").inputs['Emission Strength']
    for g in range(FIRST-2,LAST+4):
        pt = route(g,summit.view)
        sc.render.motion_blur_shutter=.116-.064*smooth(2323.,2328.,g)*smooth(2340.,2335.,g)+.384*smooth(2350.,2368.,g)
        s.key(sc,g,"render.motion_blur_shutter")
        cam.rotation_quaternion=Quaternion((1.,0.,0.),pt['pitch'])@Quaternion((0.,0.,1.),pt['roll'])
        cam.location = pt["location"]
        cam.data.lens = pt["focal"]
        cam.data.shift_x,cam.data.shift_y = pt["shift"]
        s.key(cam,g,'location','rotation_quaternion')
        s.key(cam.data,g,'lens','shift_x','shift_y')
        a,b = radians(pt['sun']),radians(14.+8.*smooth(2303.,2328.,g)*smooth(2354.,2338.,g))
        s.place(sun,(5000.*cos(a)*cos(b),5000.*cos(a)*sin(b),5000.*sin(a)),(0,0,0))
        sun.data.energy=pt["power"]
        earth.data.energy=.431*smooth(2302.,2320.,g)*smooth(2358.,2340.,g)
        fill=smooth(2306.,2319.,g)*smooth(2359.,2343.,g)
        glow.default_value=.0046+.0192*smooth(2337.,2365.,g)+.0219*fill
        opal.default_value=.18+.82*smooth(2349.,2364.,g)
        s.key(opal,g,'default_value')
        s.key(sun,g,'rotation_quaternion')
        s.key(sun.data,g,'energy')
        s.key(earth.data,g,'energy')
        s.key(glow,g,'default_value')

    def report(sc, g):
        pt = route(g,summit.view)
        pt["impact"] = s.follow(sc,(90.,-56.,1733.8))
        pt["center_px"] = s.follow(sc,pt["center"])
        return pt
    return lambda g:None,report


def ground_detail(m):
    """高地だけに微小な岩の反射と岩棚の陰影を加える。半径100kmの外へ自然に戻す。"""
    bs=m.node_tree.nodes.get("Principled BSDF")
    old=bs.inputs["Base Color"].links[0].from_socket
    # 日の出を示した岩脈の輝きを一旦抑え、引きの光量で改訂1の比率へ戻す。
    vein=old.node
    if vein.type!='VECT_MATH' or vein.operation!='MULTIPLY':
        raise ValueError("月面の岩脈マテリアルを照合できない")
    soft=s.node(m,'MixRGB')
    s.feed(m,soft,1,vein.inputs[0].links[0].from_socket)
    s.feed(m,soft,2,old)
    old=soft.outputs[0]
    p=s.node(m,"TexCoord").outputs["Object"]
    span=s.vec(m,"SUBTRACT",p,(98.,-46.,1734.))
    length=s.channel(m,"VectorMath",span,operation="LENGTH",port=1)
    field=s.ramp(m,s.mathnode(m,'MULTIPLY',length,.005),[(.19,(1.,)*3),(.52,(.67,)*3),(.92,(0.,)*3)])
    dust=s.noise(m,p,8.14,4.,.59,.377)
    blocks=s.noise(m,p,2.864,6.,.638,.419)
    rocks=s.mathnode(m,"MULTIPLY_ADD",dust,.317,s.mathnode(m,"MULTIPLY",blocks,.683))
    tone=s.ramp(m,rocks,[(.285,(.518,)*3),(.426,(.793,)*3),(.527,(.986,)*3),
                           (.609,(1.151,)*3),(.712,(1.286,)*3)])
    refl=s.vec(m,'ADD',s.vec(m,'MULTIPLY',field,s.vec(m,'SUBTRACT',tone,(1.,)*3)),(1.,)*3)
    color=s.vec(m,"MULTIPLY",old,refl)
    s.feed(m,bs,"Base Color",color)
    s.feed(m,bs,"Emission Color",color)
    # 頂部の細かい割れ目は既存法線の上でのみ向きを変える。
    original=bs.inputs['Normal'].links[0].from_socket
    bump=s.node(m,'Bump')
    s.feed(m,bump,'Normal',original)
    s.feed(m,bump,'Strength',s.mathnode(m,'MULTIPLY',field,.296))
    s.feed(m,bump,'Distance',.0079)
    s.feed(m,bump,'Height',rocks)
    s.feed(m,bs,'Normal',bump.outputs[0])
    return soft.inputs[0]
