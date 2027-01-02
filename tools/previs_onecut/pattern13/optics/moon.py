"""同じ月面の立体原板に、対物側からの進入と上昇のカメラを追加する。"""
from math import cos,sin,radians
from mathutils import Quaternion
import bpy
import stage as s
import summit
from clock9 import smooth
from optics.impact import erode
from optics.refine import construction
from optics.path import FIRST, LAST
from optics.graze import route,glide


def build(sc, draft, picks):
    _, _ = construction(summit, sc, draft)
    erode(sc.objects["Terminator • eastern ridge"])
    cam = sc.camera
    sun,earth = (sc.objects[k] for k in ("Dawn","Earthshine"))
    # 環壁の向かいの高地から戻る光。広い角度の斜光で段差を拾い、窪地の暗さは残す。
    scatter=s.light("Regolith • terrace return","SUN",(.979,.97,.954),0.,
                    (-3103.,-1537.,1510.),(0.,0.,0.),9.13)
    # 太陽は変えず、日向からの照り返しを影の縁まで広く回す。
    bounce=s.light("Scarp • illuminated slope","SUN",(.985,.975,.948),0.,
                   (3790.,1440.,1697.),(0.,0.,0.),12.4)
    for thing in (cam,cam.data,sun,sun.data,earth.data):
        thing.animation_data_clear()
    cam.data.type = 'PERSP'
    cam.data.clip_end = 1200000.
    cam.data.clip_start = 1.
    cam.rotation_mode = 'QUATERNION'
    sc.frame_start, sc.frame_end = FIRST,LAST
    sc.render.motion_blur_shutter = .142
    sc.cycles.use_denoising = False
    sc.cycles.filter_width = 1.083
    sc.cycles.adaptive_min_samples = max(8,sc.cycles.samples//2)
    material = sc.objects["Terminator • eastern ridge"].data.materials[0]
    material.node_tree.animation_data_clear()
    haze=approaching(material)
    opal,plain=ground_detail(material)
    glow = material.node_tree.nodes.get("Principled BSDF").inputs['Emission Strength']
    for g in range(FIRST-2,LAST+4):
        pt = route(g,summit.view)
        # 光源・露光時間・地形の明度も飛行中の位置に連動させる。キーは上映Gのまま。
        t=glide(g)
        # 大気のない地表。斜めに動く前景の階段状の丘を流しすぎないようにする。
        sc.render.motion_blur_shutter=(.111-.058*smooth(2305.,2314.,t)+.016*smooth(2319.,2324.,t)
                                       -.052*smooth(2317.,2326.,t)*smooth(2345.,2337.,t)
                                       -.021*smooth(2352.,2367.,t)
                                       -.062*smooth(2288.,2302.,t)*smooth(2316.,2308.,t)
                                       # レンズを越えて加速する月面の周辺。焦点の合う中心は静かに保つ。
                                       +.016*smooth(2306.,2308.,t)*smooth(2312.,2309.,t)
                                       # 引きで速く流れる周辺の段丘は、露光時間を短くして岩の角を残す。
                                       -.0365*smooth(2339.,2345.,t)*smooth(2353.,2349.,t))
        s.key(sc,g,"render.motion_blur_shutter")
        cam.rotation_quaternion=(Quaternion((0.,0.,1.),pt['yaw'])@
                                 Quaternion((1.,0.,0.),pt['pitch'])@
                                 Quaternion((0.,0.,1.),pt['roll']))
        cam.location = pt["location"]
        cam.data.lens = pt["focal"]
        cam.data.shift_x,cam.data.shift_y = pt["shift"]
        s.key(cam,g,'location','rotation_quaternion')
        s.key(cam.data,g,'lens','shift_x','shift_y')
        a,b = radians(pt['sun']),radians(14.+8.*smooth(2310.,2328.,t)*smooth(2354.,2338.,t))
        s.place(sun,(5000.*cos(a)*cos(b),5000.*cos(a)*sin(b),5000.*sin(a)),(0,0,0))
        sun.data.energy=pt["power"]
        # 引きで夜側の海が入る数コマ後まで地球照を保ち、その後で改訂1の暗部に渡す。
        earth.data.energy=.557*smooth(2300.,2317.,t)*smooth(2367.,2349.,t)
        fill=smooth(2306.,2319.,t)*smooth(2366.,2351.,t)
        return_light=smooth(2317.,2327.,t)*smooth(2351.,2340.,t)
        # 真下を見る間に孔底で短くなる影は、対岸からの反射光でも追えるようにする。
        terrace=smooth(2309.,2317.,t)*smooth(2327.,2319.,t)
        earth.data.energy+=.221*terrace
        earth.data.energy-=.483*return_light
        scatter.data.energy=.517*return_light
        bounce.data.energy=.833*return_light
        sun.data.energy-=.463*return_light
        s.key(bounce.data,g,'energy')
        s.key(scatter.data,g,'energy')
        glow.default_value=.0046+.0192*smooth(2337.,2365.,t)+.00487*fill-.00867*return_light
        opal.default_value=.18+.82*smooth(2349.,2364.,t)
        plain.default_value=smooth(2303.,2313.,t)*smooth(2364.,2352.,t)
        # 太陽が高く光軸に近づくほど、中央の玄武岩の影も細粒の後方散乱で明るくなる。
        haze.default_value=.208*smooth(15.3,23.9,pt['sun'])*smooth(2337.,2328.,t)
        s.key(haze,g,'default_value')
        s.key(plain,g,'default_value')
        s.key(opal,g,'default_value')
        s.key(sun,g,'rotation_quaternion')
        s.key(sun.data,g,'energy')
        s.key(earth.data,g,'energy')
        s.key(glow,g,'default_value')

    def report(sc, g):
        pt = route(g,summit.view)
        pt["terrain_time"] = glide(g)
        pt["impact"] = s.follow(sc,(90.,-56.,1733.8))
        pt["center_px"] = s.follow(sc,pt["center"])
        return pt
    return lambda g:None,report


def approaching(m):
    """月の表側を球面に割り当てる。中央の高地は往路・復路とも同じ地形と材質。"""
    from math import pi
    from clock9 import INPUT,check,sha
    from optics.path import EARTH, NEAR, FIXED, OCCULT
    file=INPUT/'lroc_color_16bit_srgb_16k.tif'
    check(sha(file)=='b98fdc430a210018dbeb0da708af186b8e55bfe70d0275f1e901d92837999746',
          "表側の月面LROC")
    old,=[n for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image.name.startswith("lunar.png")]
    pins=[link.to_socket for link in old.outputs[0].links]
    check(pins,"月の反射率の入力")
    p=s.node(m,"TexCoord").outputs["Object"]
    xyz=s.vec(m,"NORMALIZE",p)
    # register.spherical と同じ経度、緯度、ロールを物体の空間で解く。
    lon,lat,roll=map(radians,EARTH[:3])
    def dot(ax):
        return s.channel(m,"VectorMath",xyz,ax,operation="DOT_PRODUCT",port=1)
    x=dot((cos(roll),-sin(roll),0.))
    y=dot((sin(roll)*cos(lat),cos(roll)*cos(lat),sin(lat)))
    z=dot((-sin(roll)*sin(lat),-cos(roll)*sin(lat),cos(lat)))
    u=s.mathnode(m,"MULTIPLY_ADD",s.mathnode(m,"ARCTAN2",x,z),.5/pi,.5+lon*.5/pi)
    v=s.mathnode(m,"MULTIPLY_ADD",s.mathnode(m,"ARCSINE",y),1./pi,.5)
    node=s.node(m,"TexImage",image=bpy.data.images.load(str(file),check_existing=True),
                interpolation='Linear',extension='REPEAT')
    node.image.colorspace_settings.name="Non-Color"
    s.feed(m,node,0,s.channel(m,"CombineXYZ",u,v,.0))
    # 元の海の境界を階調でつなぐ。日向は望遠鏡越しのハイライトに余裕を取る。
    value=s.ramp(m,node.outputs[0],[(t,(k,)*3) for t,k in [
             (.31,.056),(.45,.103),(.56,.213),(.646,.343),(.735,.508),
             (.817,.671),(.92,.826),(1.,.954)]])
    # 最接近時は地平線の裏に隠れている遠方だけが改訂1の方位に戻る。
    # 露出している地形に対する2つの面の寄与が動かないことを別途検査する。
    point=s.vec(m,'SUBTRACT',p,NEAR)
    radius=s.channel(m,"VectorMath",point,operation="LENGTH",port=1)
    distant=s.ramp(m,s.mathnode(m,'MULTIPLY',radius,.001),[
        (FIXED*.001,(0.,)*3),(.611,(.157,)*3),(.75,(.881,)*3),(.849,(1.,)*3)])
    factor=s.node(m,"Value").outputs[0]
    factor.node.label='Beyond skyline'
    for g in range(OCCULT[0]-2,OCCULT[1]+3):
        factor.default_value=1.-smooth(*OCCULT,g)
        s.key(factor,g,'default_value')
    alpha=s.mathnode(m,"MULTIPLY",distant,factor)
    haze=s.node(m,"Value").outputs[0]
    center=s.channel(m,'MixRGB',haze,old.outputs[0],(.297,.297,.297,1.))
    target=s.channel(m,'MixRGB',alpha,center,value)
    for socket in pins:
        m.node_tree.links.new(target,socket)
    return haze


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
    field=s.ramp(m,s.mathnode(m,'MULTIPLY',length,.005),[(.32,(1.,)*3),(.58,(.71,)*3),(.95,(0.,)*3)])
    dust=s.noise(m,p,8.14,4.,.59,.377)
    blocks=s.noise(m,p,2.864,6.,.638,.419)
    rocks=s.mathnode(m,"MULTIPLY_ADD",dust,.206,s.mathnode(m,"MULTIPLY",blocks,.794))
    tone=s.ramp(m,rocks,[(.285,(.632,)*3),(.426,(.853,)*3),(.527,(.993,)*3),
                           (.609,(1.083,)*3),(.712,(1.193,)*3)])
    refl=s.vec(m,'ADD',s.vec(m,'MULTIPLY',field,s.vec(m,'SUBTRACT',tone,(1.,)*3)),(1.,)*3)
    color=s.vec(m,"MULTIPLY",old,refl)
    # 引きで中央高地から低い海へ移る範囲。視差の付く数 km の基盤岩を格子に固定する。
    shelf=s.ramp(m,s.mathnode(m,'MULTIPLY',length,.001),[
        (.098,(0.,)*3),(.252,(.722,)*3),(.618,(1.,)*3),(.879,(.68,)*3),(1.,(0.,)*3)])
    scree=s.noise(m,p,.319,4.,.621,.264)
    shoals=s.ramp(m,scree,[(.217,(.771,)*3),(.395,(.891,)*3),(.497,(.996,)*3),
                            (.614,(1.131,)*3),(.831,(1.221,)*3)])
    highland=s.node(m,'Value').outputs[0]
    # 露頭にも平原と同じ斜光・遮蔽が掛かるよう、発光させずに反射率を変える。
    fresh=s.node(m,"Attribute",attribute_name="Highland outcrop").outputs["Fac"]
    chalk=s.mathnode(m,'MULTIPLY_ADD',fresh,highland,1.)
    plainlight=s.mathnode(m,'MULTIPLY_ADD',highland,-.048,1.)
    color=s.vec(m,'MULTIPLY',color,s.mathnode(m,'MULTIPLY',plainlight,chalk))
    # 太陽が高い間も、埋まった孔底と新しい縁は反射率が違う。
    # 実際の変位を使うので、遠景に見えた暗い底と近くの小斜面が同じ場所に残る。
    rock=s.node(m,"Attribute",attribute_name="Highland detail (km)").outputs["Fac"]
    delta=s.mathnode(m,'MULTIPLY_ADD',rock,.266,.5)
    basalt=s.ramp(m,delta,[(.045,(.682,)*3),(.236,(.77,)*3),(.416,(.924,)*3),
                           (.5,(1.,)*3),(.627,(1.092,)*3),(.911,(1.133,)*3)])
    contrast=s.channel(m,'MixRGB',highland,(1.,1.,1.,1.),basalt)
    color=s.vec(m,'MULTIPLY',color,contrast)
    outer=s.mathnode(m,"MULTIPLY",highland,shelf)
    effect=s.vec(m,'MULTIPLY',outer,s.vec(m,'SUBTRACT',shoals,(1.,)*3))
    color=s.vec(m,'MULTIPLY',color,s.vec(m,'ADD',effect,(1.,)*3))
    # 影の中を一律に持ち上げず、段丘の内側ほど地表の照り返しを弱める。
    ao=s.node(m,'AmbientOcclusion',samples=3,only_local=True)
    s.feed(m,ao,'Distance',6.92)
    # 俯瞰でも環壁の根元の密度を残す。直射のある場所では照り返しの違いだけが残る。
    # 引きは原板に戻すため、彫りを足した範囲以外の反射率はそのまま。
    direct=s.mathnode(m,"MULTIPLY",field,s.mathnode(m,'SUBTRACT',ao.outputs['AO'],1.))
    occlusion=s.mathnode(m,'MULTIPLY_ADD',direct,.781,1.)
    s.feed(m,bs,"Base Color",s.vec(m,'MULTIPLY',color,occlusion))
    shade=s.mathnode(m,'MULTIPLY_ADD',ao.outputs['AO'],.622,.378)
    lift=s.mathnode(m,'MULTIPLY_ADD',field,s.mathnode(m,'SUBTRACT',shade,1.),1.)
    s.feed(m,bs,"Emission Color",s.vec(m,"MULTIPLY",color,lift))
    # 頂部の細かい割れ目は既存法線の上でのみ向きを変える。
    original=bs.inputs['Normal'].links[0].from_socket
    bump=s.node(m,'Bump')
    s.feed(m,bump,'Normal',original)
    s.feed(m,bump,'Strength',s.mathnode(m,'MULTIPLY',field,.269))
    s.feed(m,bump,'Distance',.0128)
    s.feed(m,bump,'Height',rocks)
    s.feed(m,bs,'Normal',bump.outputs[0])
    return soft.inputs[0],highland
