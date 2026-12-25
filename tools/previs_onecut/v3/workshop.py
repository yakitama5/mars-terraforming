"""机、読書灯、窓越しの反射光。元の収録データを読み取り専用にする。"""
from math import sin,cos,pi,radians
import bpy
from mathutils import Matrix,Vector,Quaternion
from materials import Shader,material,connect
from flight import curve
from camera_path import mix
from desk_check import PAPER
from designer_bank import GROUP,BANK,PENCIL,RULER,append
from moonlight import HOME

UP=Vector((0.,0.,1.))
ROOM_Q=Quaternion(UP,radians(-106))
ORIGIN=HOME-ROOM_Q@Vector((0,2.35,1.62))
SHEET=Vector(PAPER)
ORBIT=Quaternion(UP,radians(-16))
DAY_CUT=634
LAMP_SHIFT=-.118


def space(p):
    return ORIGIN+ROOM_Q@Vector(p)


def select(sc):
    sc.frame_set(92)
    room=sc.objects['Workshop_Root']
    keep={room,sc.camera}
    for child in room.children:
        if (child.name in ('Harbor designer',PENCIL,RULER,'WS_AccessorySheet_Cover')
                or child.name.startswith(('WS_WindowGlass','WS_RightFrame','WS_AccessorySheet_'))
                or child.type=='LIGHT'):
            continue
        if not child.name.startswith('WS_'):
            raise ValueError(child.name)
        keep.update({child,*child.children_recursive})
    bpy.data.batch_remove(ids=[o for o in bpy.data.objects if o not in keep])
    sc.animation_data_clear()
    sc.world=None
    sc.render.use_simplify=False
    sc.render.use_freestyle=False
    sc.frame_start=1
    sc.camera.data.shift_x=sc.camera.data.shift_y=0.
    for o in keep:
        o.animation_data_clear()
        if o.data:
            o.data.animation_data_clear()
        if o.type=='ARMATURE':
            raise ValueError('旧骨格が残留')
    for m in bpy.data.materials:
        m.animation_data_clear()
        if m.node_tree:
            m.node_tree.animation_data_clear()
    bpy.data.orphans_purge(do_recursive=True)
    room.rotation_mode='QUATERNION'
    room.rotation_quaternion=ROOM_Q
    room.location=ORIGIN
    sc.objects['WS_Blueprint_Sheet'].location=SHEET
    sc.objects['WS_Desk_Books'].location=(-.285,1.131,.78)
    sc.objects['WS_Desk_Books'].rotation_euler.z+=radians(59.)
    for o in room.children:
        if o.name in ('WS_Tripo_Mug4K','WS_Mug_Coffee','WS_Tripo_DraftingCompass'):
            o.location.x+=LAMP_SHIFT
        if o.name.startswith(('WS_Forma_CompassCase','WS_Compass_')):
            o.location+=Vector((-.123,-.372,0.))
        if o.name.startswith('WS_Win_PilasterR'):
            o.location.x+=.376
    # 右隅の細い光線は椅子の背の鏡面。布張りの背にして目立たせない。
    chair=sc.objects['WS_Engineer_Chair1']
    fabric,s,end=material('Wine mohair')
    p=s.node('BsdfPrincipled')
    v=s.node('TexCoord').outputs['Generated']
    q=s.noise(v,91.,4,.583)
    s.set(p,Base_Color=s.mix(q,(.006,.002,.001),(.033,.009,.003)),Sheen_Weight=.013,
          Sheen_Roughness=.831,Roughness=.881,Specular_IOR_Level=.028)
    s.out(end,'Surface',p.outputs[0])
    chair.active_material=fabric
    return sc


def drive(node,key):
    socket=node.inputs[key]
    if socket.links:
        return socket.links[0].from_socket
    value=socket.default_value
    return tuple(value) if socket.type in ('RGBA','VECTOR') else value


def aged(m,shade=False,amount=.18):
    if not m.node_tree:
        return
    s=Shader(m.node_tree)
    bsdf=next((n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bsdf:
        return
    p=s.node('TexCoord').outputs['Generated']
    dust=s.noise(p,19.,5,.7)
    lines=s.noise(s.vec('MULTIPLY',p,(1.,1.,24.)),29.,4,.57,.31)
    grain=s.noise(p,370.,3,.62)
    scrape=s.range(lines,.681,.748)
    albedo=drive(bsdf,'Base Color')
    if shade:
        color=s.node('SeparateColor',albedo)
        green=s.range(s.calc('SUBTRACT',color.outputs[1],color.outputs[0]),.002,.066)
        enamel=s.vec('MULTIPLY',albedo,(.29,.80,.46))
        base=s.mix(green,albedo,enamel)
        s.set(bsdf,Base_Color=s.mix(s.mul(scrape,.43),base,(.23,.119,.038)),
              Metallic=s.add(.56,s.mul(.25,s.calc('SUBTRACT',1.,green))),
              Coat_Weight=.39,Coat_Roughness=s.range(dust,.29,.72,.085,.24))
        gloss=s.range(dust,.23,.73,.165,.363)
    else:
        s.set(bsdf,Base_Color=s.mix(s.mul(amount,s.range(dust,.49,.71)),albedo,(.094,.050,.023)))
        gloss=drive(bsdf,'Roughness')
    scratch=s.add(s.mul(grain,.34),s.mul(.66,scrape))
    normal=drive(bsdf,'Normal') if bsdf.inputs['Normal'].is_linked else None
    bump=s.node('Bump')
    s.set(bump,Strength=.18,Distance=.000145,Height=scratch)
    if normal is not None:
        s.set(bump,Normal=normal)
    s.set(bsdf,Normal=bump.outputs[0],Roughness=s.add(gloss,s.range(scratch,.12,.69,-.037,.122)))


def practical(sc,room):
    lamp=sc.objects['WS_Bankers_Lamp']
    lamp.location.x+=LAMP_SHIFT
    metal=next(o for o in lamp.children_recursive if o.type=='MESH')
    aged(metal.active_material,True)
    # 球の中のコイルを直接撮る。拡散光は同位置のランプでサンプリングする。
    bulb=sc.objects['WS_Lamp_GlowingBulb']
    bulb.location=(-.570+LAMP_SHIFT,.603,1.057)
    bulb.rotation_euler.z=lamp.rotation_euler.z
    bulb.scale=(.84,2.28,.78)
    bulb.data.materials.clear()
    mat,s,out=material('Borosilicate • 1.47')
    glass=s.node('BsdfPrincipled')
    s.set(glass,Base_Color=(.986,.946,.864),Roughness=.052,IOR=1.47,Transmission_Weight=1.,Coat_Weight=.24)
    rays=s.node('LightPath')
    clear=s.node('BsdfTransparent').outputs[0]
    surface=s.node('MixShader',rays.outputs['Is Shadow Ray'],glass.outputs[0],clear).outputs[0]
    connect(s.tree,out.inputs['Surface'],surface)
    bulb.data.materials.append(mat)
    sub=bulb.modifiers.new('Round envelope','SUBSURF')
    sub.levels=1
    sub.render_levels=2
    wall=bulb.modifiers.new('Envelope • 0.61 mm','SOLIDIFY')
    wall.thickness=.00061
    filament=bpy.data.curves.new('Wound filament','CURVE')
    filament.dimensions='3D'
    filament.bevel_depth=.00034
    filament.bevel_resolution=2
    path=filament.splines.new('POLY')
    path.points.add(360)
    for j,pt in enumerate(path.points):
        u=j/360.
        a=pi*48.*u
        pt.co=(.0017*sin(a),.076*(u-.5),-.0035+.0017*cos(a)+.0015*cos(2*pi*u),1.)
    lamp_wire=bpy.data.objects.new('Tungsten',filament)
    sc.collection.objects.link(lamp_wire)
    lamp_wire.parent=room
    lamp_wire.location=bulb.location
    lamp_wire.rotation_euler=bulb.rotation_euler
    m,s,out=material('Tungsten • 2740 K')
    glow=s.node('Blackbody',2740.).outputs[0]
    s.out(out,'Surface',s.node('Emission',glow,14.).outputs[0])
    filament.materials.append(m)
    supports=bpy.data.curves.new('Lead wires','CURVE')
    supports.dimensions='3D'
    supports.bevel_depth=.00051
    supports.bevel_resolution=2
    stem=bpy.data.objects.new('Filament supports',supports)
    sc.collection.objects.link(stem)
    stem.parent=lamp_wire
    for side in (1,-1):
        spline=supports.splines.new('POLY')
        spline.points.add(3)
        for p,co in zip(spline.points,((0.,.038*side,-.0003),
                                      (.0034*side,.038*side,.003),
                                      (.0034*side,-.035,.005),
                                      (.0034*side,-.043,.002))):
            p.co=(*co,1.)
    m,s,out=material('Nickel supply')
    p=s.node('BsdfPrincipled')
    s.set(p,Base_Color=(.102,.088,.057),Roughness=.36,Metallic=.862)
    s.out(out,'Surface',p.outputs[0])
    supports.materials.append(m)
    return bulb,lamp_wire


def illumination(sc,room):
    lamps={}
    def light(name,p,target,watts,rgb,size,spot=0,spread=128.):
        data=bpy.data.lights.new(name,'SPOT' if spot else 'AREA')
        ob=bpy.data.objects.new(name,data)
        ob.parent=room
        if name in ('Lit vellum','Green shade return','Glancing pages','Brass lip'):
            p=Vector(p)+Vector((LAMP_SHIFT,0,0))
            if name=='Brass lip':
                target=Vector(target)+Vector((LAMP_SHIFT,0,0))
        ob.location=p
        ob.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
        data.color=rgb
        data.energy=watts
        if spot:
            data.spot_size=radians(spot)
            data.spot_blend=.72
            data.shadow_soft_size=size
        else:
            data.shape='DISK'
            data.size=size
            data.spread=radians(spread)
        sc.collection.objects.link(ob)
        if name in ('Temple','Reflected moon','Ivory bounce','Leather return','Print'):
            ob.visible_glossy=False
            data.specular_factor=.12
        lamps[name]=(ob,watts)
    light('Lit vellum',(-.554,.592,1.031),(-.27,.462,.78),10.4,(1.,.556,.221),.075,131.)
    light('Green shade return',(-.47,.649,1.112),(.45,.50,1.154),6.21,(1.,.619,.31),.282,spread=102.)
    light('Ivory bounce',(.03,.47,.842),(.55,.36,1.27),1.8,(1.,.63,.352),.65)
    light('Glancing pages',(-.48,.495,1.108),(-1.19,1.035,1.304),24.,(1.,.622,.30),.127,84.)
    light('Reflected moon',(.49,1.514,1.805),(.47,.38,1.17),14.,(.378,.555,1.),1.02,spread=68.)
    light('Temple',(.456,1.473,1.60),(.467,.404,1.252),20.,(.434,.647,1.),.10,31.)
    light('Brass lip',(-.426,.567,1.00),(-.589,.61,1.089),.495,(1.,.651,.274),.048,83.)
    light('Reading nook',(-.036,-.30,1.52),(-.97,1.1,1.40),3.87,(1.,.668,.418),.864,spread=97.)
    light('Leather return',(-.176,-.295,1.408),(.347,.51,1.192),1.23,(1.,.687,.431),1.26)
    light('Print',(-.363,-.086,1.821),PAPER,1.52,(1.,.703,.428),.843,spread=108.)
    light('Eye',(-.236,.082,1.627),(.352,.478,1.25),2.77,(1.,.823,.649),.228,26.)
    light('Draft bounce',(.035,.318,.879),(.414,.473,1.21),1.81,(1.,.782,.506),.229,49.)
    lamps['Draft bounce'][0].visible_glossy=False
    light('Crown',(.93,.915,1.81),(.45,.496,1.327),26.,(.47,.62,.94),.148,41.)
    lamps['Crown'][0].visible_glossy=False
    return lamps


def group(sc,title,members):
    collection=bpy.data.collections.new(title)
    sc.collection.children.link(collection)
    for ob in members:
        for old in list(ob.users_collection):
            old.objects.unlink(ob)
        collection.objects.link(ob)
    return collection


def available(layer,category,active):
    container=layer.layer_collection.children[category.name]
    if container.exclude==active:
        container.exclude=not active


class Study:
    def __init__(self,sc):
        self.room=sc.objects['Workshop_Root']
        paper=sc.objects['WS_Blueprint_Sheet'].active_material
        self.ink,self.notes=ink_lift(paper)
        for node in paper.node_tree.nodes:
            if node.type=='VALUE' and node.label in ('BP_Base_Emit','BP_Dawn_Wash'):
                node.outputs[0].default_value=0.
            if node.type=='BSDF_PRINCIPLED':
                node.inputs['Emission Strength'].default_value=0.
                for link in list(node.inputs['Emission Strength'].links):
                    paper.node_tree.links.remove(link)
        for k in ('WS_Desk_Top','WS_Win_SillMain'):
            aged(sc.objects[k].active_material,False,.085)
        self.bulb=practical(sc,self.room)
        self.lamps=illumination(sc,self.room)
        actor=append(sc,BANK)
        graphite(sc)
        actor.parent=self.room
        import portrait
        self.hair=portrait.groom(sc)
        chair=sc.objects['WS_Engineer_Chair']
        for f,x in ((1,.76),(334,.76),(381,.8464),(402,.8464),(463,1.)):
            chair.location.x=x
            chair.keyframe_insert('location',frame=f)
        tools={sc.objects[k] for k in (PENCIL,RULER,'Pencil socket')}
        for o in list(tools):
            tools.update(o.children_recursive)
        self.tools=group(sc,'Drawing tools',tools)
        body=set(actor.children_recursive)-tools
        body.update({actor,chair,*chair.children_recursive})
        self.actor=group(sc,'Artist and chair',body)
        # 真俯瞰では紙の全面と机の両端しか見えない。カメラが向こう側へ回る
        # 前に卓上小物を除外し、海の中へ半透明の器や筆記具を残さない。
        side=set()
        for o in self.room.children:
            if o.name.startswith(('WS_Bankers_Lamp','WS_Lamp_GlowingBulb','WS_Tripo_Mug',
                'WS_Mug_Coffee','WS_Forma_CompassCase','WS_Compass_','WS_Tripo_DraftingCompass',
                'WS_Desk_Books','WS_Forma_SlideRule','WS_Tripo_SetSquares','Tungsten')):
                side.update({o,*o.children_recursive})
        self.props=group(sc,'Tools outside the paper',side)
        self.set=group(sc,'Night office',{self.room,*self.room.children_recursive}-body-tools-side)
        self.collections=[self.set,self.actor,self.tools,self.props]

    def update(self,layer,n):
        self.ink.default_value=curve(n,522.,34.)
        self.notes.default_value=curve(n,558.,39.)
        status=(18<=n<DAY_CUT,28<=n<=494,31<=n<511,36<=n<511)
        for collection,active in zip(self.collections,status):
            available(layer,collection,active)
        for name,(obj,power) in self.lamps.items():
            factor=1.
            if name=='Print':
                factor+=5.7*curve(n,303,143)
            if name in ('Crown','Eye'):
                factor*=1.-.94*curve(n,241,54)
            if name=='Draft bounce':
                factor*=curve(n,153.,31.)*(1.-curve(n,236.,52.))
            if name in ('Ivory bounce','Temple','Reflected moon'):
                factor-=.78*curve(n,287,146)
            if name in ('Lit vellum','Glancing pages'):
                factor-=.32*curve(n,377,81)
            if name in ('Lit vellum','Glancing pages','Brass lip','Green shade return'):
                factor*=1.-.995*curve(n,534.,47.)
            obj.data.energy=power*factor*(1.-.746*curve(n,518.,58.))
        return status


def ink_lift(m):
    """角錐・円筒・フィンの投影幅だけをマスクし、上端から紙地へ戻す。"""
    s=Shader(m.node_tree)
    image=next(n for n in s.tree.nodes if n.type=='TEX_IMAGE')
    uv=s.node('TexCoord').outputs['UV']
    x,y=s.node('SeparateXYZ',uv).outputs[:2]
    delta=s.calc('ABSOLUTE',s.calc('SUBTRACT',x,.5615))
    radius=s.add(.0274,s.range(y,.209,.308,.019,0.))
    radius=s.add(radius,s.range(y,.658,.735,0.,-.009))
    radius=s.add(radius,s.range(y,.796,.882,0.,-.012))
    mask=s.range(s.calc('SUBTRACT',delta,radius),-.002,.004,1.,0.)
    mask=s.mul(mask,s.mul(s.range(y,.141,.148),s.range(y,.914,.921,1.,0.)))
    progress=s.value('Ink to alloy',0.)
    transfer=s.range(s.add(y,s.mul(progress,.955)),.918,1.054)
    color=image.outputs['Color']
    outputs=[link.to_socket for link in color.links]
    blank=s.node('CombineXYZ',s.add(.771,s.mul(.146,x)),s.add(.28,s.mul(.643,y)),0.)
    pulp=s.node('TexImage',blank.outputs[0],image=image.image)
    ink=s.mix(s.mul(transfer,mask),color,pulp.outputs['Color'])
    labels=s.value('Dimensions to vellum',0.)
    # 隅の表題、断面図、翼の寸法線も紙面の奥から順番に素紙へ還す。
    fade=s.range(s.add(labels,s.mul(.314,y)),.315,.996)
    clean=s.mix(fade,ink,pulp.outputs['Color'])
    for o in outputs:
        s.tree.links.new(clean,o)
    return progress,labels


def graphite(sc):
    """把持と接触を検証した六角軸。先端にだけ黒鉛の硬いハイライトを残す。"""
    tip=next(o for o in sc.objects[PENCIL].children_recursive if o.type=='MESH')
    for m in set(tip.data.materials):
        if not m or not m.node_tree:
            continue
        s=Shader(m.node_tree)
        dst=next(n for n in s.tree.nodes if n.type=='OUTPUT_MATERIAL')
        base=dst.inputs['Surface'].links[0].from_socket
        v=s.node('TexCoord').outputs['Object']
        z=s.node('SeparateXYZ',v).outputs[2]
        q=s.noise(v,548.,4,.61)
        height=s.add(z,s.mul(.00072,q))
        lead=s.range(height,.00426,.00433,1.,0.)
        graphite=s.node('BsdfPrincipled')
        s.set(graphite,Base_Color=(.012,.013,.015),Metallic=.277,
              Roughness=s.range(q,.29,.73,.271,.467))
        s.out(dst,'Surface',s.node('MixShader',lead,base,graphite.outputs[0]).outputs[0])
