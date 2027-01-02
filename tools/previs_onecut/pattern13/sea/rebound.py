"""帆の裏から受ける月明かり。至近を流れる間は海の面光源を布から離す。"""
import bpy
import numpy as np
from mathutils import Vector, Quaternion
from clock9 import ease
import stage as s


def diffuse(sc):
    # 旧カメラ手前の波の細長い反射が、膨らませた帆の中へ入り込むのを避ける。
    # 旧作と同じG1291〜1293は保つ。初期の光量はゼロ。
    glint=sc.objects["Moving water"]
    positions=[]
    for g in range(1291,1339):
        sc.frame_set(g)
        delta=ease(1293.,1303.,g)*(1.-ease(1322.,1338.,g))
        # 一度布の陰へ外し、その後ろに広い光源を置き、回り込みのみ残す。
        shift=Vector((.0,-1.236,-.299))*delta
        positions.append((g,glint.location+shift,glint.data.energy*(1.-.386*delta),.169+.716*delta))
    for g,p,energy,size in positions:
        glint.location=p
        glint.data.energy=energy
        glint.data.size_y=size
        s.key(glint,g,"location")
        s.key(glint.data,g,"energy","size_y")


def ratlines(sc):
    """逆光を横切る縄梯子。帆の縫い目より太くする。"""
    for ob in sc.objects:
        if ob.name.startswith('Ratlines') and ob.type=='CURVE':
            ob.data.bevel_depth=.01762


def breaking(sc):
    """法線を風で乱し、泡の濃い部分には空を広く映す。"""
    water=sc.objects['Swell • ship frame']
    m=water.data.materials[0]
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    wind=next(n.outputs[0] for n in m.node_tree.nodes if n.type=='VECT_MATH' and n.operation=='ADD')
    def mad(x,a,b):return s.mathnode(m,'MULTIPLY_ADD',x,a,b)
    def mul(x,y):return s.mathnode(m,'MULTIPLY',x,y)
    def cut(x):return s.mathnode(m,'MINIMUM',1.,s.mathnode(m,'MAXIMUM',0.,x))
    shot=s.node(m,'Value').outputs[0]
    # この補助の反射は初めに船影が現れてから、甲板を越えるまでの遠景に限る。
    for g,k in ((1291,.0),(1310,.0),(1329,1.),(1398,1.),(1437,.0)):
        shot.default_value=k
        s.key(shot,g,'default_value')
    foam=s.node(m,'Attribute',attribute_name='Foam').outputs['Fac']
    p=s.node(m,'TexCoord').outputs["Object"]
    x=s.channel(m,'SeparateXYZ',p)
    bow=s.ramp(m,mad(x,.03125,.518),[(.12,(.429,)*3),(.629,(.553,)*3),(.881,(1.,)*3)])
    rush=s.noise(m,s.vec(m,"MULTIPLY",wind,(.86,1.933,1.47)),2.79,4.12,.637,.664)
    texture=s.noise(m,s.vec(m,"MULTIPLY",wind,(1.57,.71,.89)),9.37,3.44,.547,.347)
    # 二つの波列の交点に風の斑を通して、月の道を均一な横縞にしない。
    gust=s.noise(m,s.vec(m,"MULTIPLY",wind,(.99,.57,1.)),.863,3.97,.673,.457)
    patch=cut(mad(gust,3.82,-1.381))
    sheet=cut(mad(rush,3.1,mad(texture,2.79,mad(patch,.839,-3.05))))
    spray=mul(shot,mul(sheet,mul(bow,cut(mad(foam,1.27,-.225)))))
    ambient=bs.inputs['Emission Color'].links[0].from_socket
    foamlight=s.vec(m,"MULTIPLY",(.072,.102,.128),spray)
    s.feed(m,bs,'Emission Color',s.vec(m,'ADD',ambient,foamlight))
    for key in ("Roughness","Coat Roughness"):
        prev=bs.inputs[key].links[0].from_socket
        s.feed(m,bs,key,mad(shot,mad(sheet,.021,mad(patch,.033,.009)),prev))
    bump=s.node(m,'Bump')
    s.feed(m,bump,'Normal',bs.inputs['Normal'].links[0].from_socket)
    s.feed(m,bump,'Distance',.0241)
    s.feed(m,bump,'Strength',mul(shot,.523))
    s.feed(m,bump,'Height',mad(texture,.312,mad(rush,.448,mul(gust,1.793))))
    for key in ('Normal','Coat Normal'):
        s.feed(m,bs,key,bump.outputs[0])
    for label,energy in [('Bow • splash curtain',.293),('Spray • drops',.13)]:
        bs=next(n for n in sc.objects[label].data.materials[0].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        strength=bs.inputs['Emission Strength']
        old=strength.default_value
        for g,k in ((1291,old),(1322,old),(1343,energy),(1376,energy),(1394,.604*energy),(1417,old)):
            strength.default_value=k
            s.key(strength,g,'default_value')


def rim(sc):
    root=sc.objects['Moonlight • rim'].parent
    for name,receiver,source,at,power,size in [
            ("Quarterlight • cloth","Watch • moon",(-7.59,-.146,5.484),(-5.94,-1.036,4.74),112.,(.478,1.003)),
            ("Quarterlight • hat","Watch • moon",(-5.52,.408,5.66),(-5.92,-1.166,4.991),96.,(.619,.941)),
            ("Quarterlight • index","Sky • astrolabe",(-5.104,.063,5.572),(-5.772,-1.24,5.013),87.,(.442,.76)),
            ("Quarterlight • steps","Wake • timber",(-7.89,-.485,5.061),(-6.922,-.781,3.944),135.,(.629,1.273))]:
        color=(.594,.791,1.) if name.endswith('hat') else (1.,.612,.342)
        lamp=s.light(name,"AREA",color,power,source,at,size)
        lamp.parent=root
        lamp.light_linking.receiver_collection=bpy.data.collections[receiver]
        lamp.visible_glossy=name.endswith('index') or name.endswith('hat')
        lamp.visible_transmission=False
        for g,k in ((1291,0.),(1356,.184),(1391,.574),(1398,.842),(1406,1.),(1416,.781),(1436,0.)):
            # 遠い甲板の襟と肩に、背後の桟を横切れるだけの光を残す。
            drive=1.+.704*ease(1366.,1397.,g)*ease(1416.,1402.,g) if name.endswith(("hat","cloth")) else 1.
            lamp.data.energy=power*k*drive
            s.key(lamp.data,g,'energy')

    # 人を引き立てるのは船尾の油灯、濡れた前甲板を横から照らすのは空。
    moon=s.light("Sea • first boards","AREA",(.539,.708,1.),586.,
                 (2.7,1.63,9.816),(-.83,.063,3.34),(4.3,1.48))
    moon.parent=root
    moon.visible_glossy=False
    moon.visible_transmission=False
    moon.data.spread=1.36
    for g,k in ((1291,.0),(1333,.0),(1360,.493),(1393,1.),(1415,.719),(1438,.0)):
        moon.data.energy=586.*k
        s.key(moon.data,g,'energy')

    # 照準板二枚の細い削り面だけに反射を返す。孔や測定軸は変えない。
    slots=bpy.data.collections.new("Sights • brass ends")
    for part in sc.objects:
        if part.name.startswith(('Pinnule','Vane foot')):
            slots.objects.link(part)
    for name,source,power,size,receiver in [
            ("Sights • upper",(-5.114,-1.88,5.44),13.96,(.199,.459),slots),
            ("Sights • low",(-5.387,-.379,4.784),16.89,(.274,.53),slots),
            ("Silver • cap",(-6.375,-1.951,5.72),28.14,(.48,.847),bpy.data.collections["Watch • moon"])]:
        ray=s.light(name,"AREA",(.693,.868,1.),power,source,(-5.571,-1.388,5.16),size)
        ray.parent=root
        ray.light_linking.receiver_collection=receiver
        ray.visible_transmission=False
        for g,k in ((1291,.0),(1423,.0),(1454,.71),(1478,1.),(1506,1.),(1524,.0)):
            ray.data.energy=power*k
            s.key(ray.data,g,'energy')


def reading(sc):
    # 濡れた榆の導管と潮の残る窪み。目盛りのすぐ横で濡れた面を大きな白い帯にしない。
    elm=bpy.data.materials["Wet elm • planks"]
    varnish=next(n for n in elm.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    wood=s.node(elm,'TexCoord').outputs['Object']
    runoff=s.vec(elm,'MULTIPLY',wood,(4.71,17.32,6.14))
    wet=s.noise(elm,runoff,1.68,4.,.574,.396)
    s.feed(elm,varnish,'Coat Roughness',s.mathnode(elm,'MULTIPLY_ADD',wet,.257,.086))
    s.feed(elm,varnish,'Coat Weight',s.mathnode(elm,'MULTIPLY_ADD',wet,-.667,.701))
    water=s.node(elm,'Bump')
    s.feed(elm,water,'Height',wet)
    s.feed(elm,water,'Strength',.56)
    s.feed(elm,water,'Distance',.0037)
    s.feed(elm,varnish,'Coat Normal',water.outputs[0])
    sc.objects["Lantern • planks"].data.energy*=.461
    # 姿勢を変えて空へ盤面を向けるときの返しと、手の甲の露出を分ける。
    curve=[(1291,0.),(1513,0.),(1528,.37),(1540,1.),(1563,1.),(1576,.0)]
    for name,exposure in [
            ("Moonlight • key",.662),("Moonlight • far sleeve",.81),
            ("Moonlight • sea",.474),("Moonlight • rim",.614),
            ("Lantern • rail bounce",.567),("Lantern • skin",.843),
            ("Brass • reflected horizon",1.088),("Brass • sky",.91),
            ("Brass • crest",1.064),("Lantern • brass on turn",1.928)]:
        light=sc.objects[name].data
        power=light.energy
        for g,k in curve:
            light.energy=power*(1.+k*(exposure-1.))
            s.key(light,g,'energy')
    root=sc.objects['Moonlight • rim'].parent
    # 左手の示指の腹に、低い舷側から返る光。盤の反対端と前景の拳には当てない。
    scale=s.light("Index • canvas rebound","AREA",(.99,.817,.605),0.,
                  (-5.956,-.864,4.628),(-6.147,-.938,4.666),(.148,.128))
    scale.parent=root
    scale.light_linking.receiver_collection=bpy.data.collections["Watch • nearer hand"]
    scale.visible_transmission=False
    for g,k in [(1291,0.),(1520,0.),(1533,.75),(1542,1.),(1562,1.),(1572,0.)]:
        scale.data.energy=2.26*k
        s.key(scale.data,g,'energy')
    for name,power,source,span,tone in [
            ("Brass • graticule",1.66,(-5.951,-1.038,4.789),(.266,.194),(.987,.878,.709)),
            ("Brass • deck",17.,(-5.67,-2.12,5.079),(.583,1.28),(1.,.687,.376)),
            ("Brass • thin cloud",12.8,(-5.78,-1.344,5.486),(.986,.356),(.773,.892,1.))]:
        ray=s.light(name,"AREA",tone,power,source,(-6.16,-.823,4.68),span)
        ray.parent=root
        ray.light_linking.receiver_collection=bpy.data.collections["Sky • astrolabe"]
        ray.visible_transmission=False
        for g,k in curve:
            ray.data.energy=power*k
            s.key(ray.data,g,'energy')


def sighting(cam,g):
    # 吊り環を上辺で切らず、視線から二孔までの線を寄りで見せてから盤を回り込む。
    if not 1441<=g<=1525:return
    magnify=ease(1441.,1487.,g)-ease(1487.,1525.,g)
    rise=ease(1462.,1495.,g)-ease(1495.,1513.,g)
    cam.data.lens*=1.+.368*magnify
    cam.rotation_quaternion=cam.rotation_quaternion@Quaternion((1.,0.,0.),.0375*rise)
    cam.data.dof.aperture_fstop*=1.+.273*magnify


def canvas_light(sc):
    """近い帆面に落ちる散乱と、桁をかわした後の透過の照準を合わせる。"""
    import math
    from sea.orbit import MOON
    bloom=sc.objects["Moon • cloth bloom"]
    through=sc.objects["Moon • through the driver"]
    cloth=sc.objects["Course • raised canvas"]
    cam=sc.camera
    keys=[]
    for g in range(1293,1323):
        sc.frame_set(g)
        deps=bpy.context.evaluated_depsgraph_get()
        surface=cloth.evaluated_get(deps)
        matrix=cam.matrix_world.copy()
        f=1280.*cam.data.lens/cam.data.sensor_width
        ray=matrix.to_quaternion().inverted()@MOON
        x=-f*ray.x/ray.z+108.*(1.-ease(1296.,1317.,g))
        z=360.-(171.-88.*ease(1297.,1316.,g))
        d=matrix.to_3x3()@Vector((x,z,-f)).normalized()
        world=surface.matrix_world
        inv=world.inverted()
        ok,p,_,_=surface.ray_cast(inv@matrix.translation,inv.to_3x3()@d)
        if not ok:
            raise RuntimeError(f'帆に月光が届かない G{g}')
        hit=world@p
        blend=ease(1294.,1301.,g)-ease(1313.,1322.,g)
        for obj in (through,bloom):
            if obj==bloom and g>1311:continue
            reach=1.9 if obj==through else 1.69
            # 段階的に広がる光の角径。経糸の凸凹で照射幅まで飛ばないようにする。
            r=(hit-matrix.translation).length/f
            width=min(.576,(296.-28.*ease(1296.,1310.,g))*r)
            size=2.*math.atan2(width,reach)
            energy=obj.data.energy
            if obj==through:
                energy*=1.-.142*blend
            parent=obj.parent.matrix_world.inverted() if obj.parent else None
            point=hit+reach*d
            pos=parent@point if parent else point
            aim=parent@hit if parent else hit
            turn=(aim-pos).to_track_quat('-Z','Y')
            q=obj.rotation_quaternion.copy()
            if turn.dot(q)<0.:turn.negate()
            keys.append((obj,g,obj.location.lerp(pos,blend),q.slerp(turn,blend),
                         obj.data.spot_size+(size-obj.data.spot_size)*blend,energy))
    for obj,g,position,rotation,width,energy in keys:
        obj.location=position
        obj.rotation_quaternion=rotation
        obj.data.spot_size=width
        obj.data.energy=energy
        s.key(obj,g,'location','rotation_quaternion')
        s.key(obj.data,g,'spot_size','energy')


def light_in_linen(sc):
    """檣を通る直射と繊維内で回った光。受光側は帆布だけに限定する。"""
    source=sc.objects["Moon • through the driver"]
    diffuse=source.copy()
    diffuse.name="Moon • linen scatter"
    diffuse.data=source.data.copy()
    diffuse.data.animation_data_clear()
    diffuse.data.use_shadow=False
    diffuse.data.shadow_soft_size=.182
    diffuse.data.energy=.0
    sc.collection.objects.link(diffuse)
    diffuse.light_linking.receiver_collection=source.light_linking.receiver_collection
    positions=[]
    for g in range(1302,1326):
        sc.frame_set(g)
        # 直接届く光は G1313〜1314 に檣の後ろへ入る。
        # 織り糸で散った分だけは同じ光束の中心と角度で隣からも届く。
        share=.935*(ease(1302.,1311.,g)-ease(1315.,1325.,g))
        lamp=source.data
        positions.append((g,lamp.energy,share,lamp.spot_size,tuple(lamp.color)))
    for g,total,share,size,color in positions:
        source.data.energy=total*(1.-share)
        diffuse.data.energy=total*share
        diffuse.data.color=color
        diffuse.data.spot_size=size
        s.key(source.data,g,"energy")
        s.key(diffuse.data,g,"energy","color","spot_size")


def finish(sc):
    diffuse(sc)
    canvas_light(sc)
    light_in_linen(sc)
    ratlines(sc)
    breaking(sc)
    rim(sc)
    reading(sc)
