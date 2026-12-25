"""原本の組み上がったAURORA。共通ヘルメットの首の回転中心に着席姿勢を合わせる。"""
from math import pi,radians,exp
import bpy
import numpy as np
from mathutils import Matrix as M,Vector as V,Quaternion as Q
from flight import key,curve,open_bells
import cabin
from camera_path import linear
from materials import Shader,material
from lunar_stage import frustum,shell_bounds
from moon_path import SCALE
from orbital_path import COUNT,ORBIT,X,Y,Z,WINDOW,NECK
import look
import eva

PLANE='AUR_glass_aft_flank_1'
ROOT='AURORA_ROOT'


def inventory(sc):
    root=sc.objects[ROOT]
    sc.frame_set(49)
    ship=(root.matrix_world.normalized()).inverted()
    cargo=[root,*root.children_recursive]
    names=[o.name for o in cargo if o.type!='LIGHT' and not o.name.startswith('Ion jet')]
    return names+['Mars','Mars_atmosphere','title'],(ship@sc.objects['Mars'].matrix_world).to_quaternion()


def obtain(sc,source,names):
    with bpy.data.libraries.load(str(source),link=False) as (available,target):
        if not set(names)<=set(available.objects):
            raise RuntimeError('船体の登録名が一致しない')
        target.objects=list(names)
    cargo=dict(zip(names,target.objects,strict=True))
    group=bpy.data.collections.new('AURORA | flight hardware')
    sc.collection.children.link(group)
    for name,o in cargo.items():
        if name=='title':
            o.parent=None
        group.objects.link(o)
        o.animation_data_clear()
        o.hide_render=o.hide_viewport=False
        for m in o.material_slots:
            if m.material:
                m.material.cycles.emission_sampling='NONE'
                if m.material.node_tree:
                    m.material.node_tree.animation_data_clear()
    root=cargo[ROOT]
    root.location=(0.,0.,0.)
    root.rotation_mode='QUATERNION'
    root.rotation_quaternion=Q()
    bpy.context.view_layer.update()
    if abs(root.scale.x-.9333)>.001:
        raise ValueError(('船の縮尺',root.scale.x))
    # 開口側の縁を修正する前に座標系を原組み立て時と一致させる。
    open_bells(root)
    return cargo,group


def lamp(group,root,name,power,rgb,loc,dest,width,height,diffuse=1.,spec=.72):
    data=bpy.data.lights.new(name,'AREA')
    data.color=rgb
    data.energy=power*SCALE**2
    data.shape='RECTANGLE'
    data.size=width*SCALE
    data.size_y=height*SCALE
    data.diffuse_factor=diffuse
    data.specular_factor=spec
    ob=bpy.data.objects.new(name,data)
    ob.parent=root
    # 面積まで親の拡大を再度掛けると、金面上で器具が窓を占有する。
    ob.scale=(1./(SCALE*root.scale.x),)*3
    ob.location=V(loc)/root.scale.x
    ob.rotation_euler=(V(dest)-V(loc)).to_track_quat('-Z','Y').to_euler()
    ob.visible_glossy=False
    ob.visible_transmission=False
    group.objects.link(ob)
    return ob


def sunlight(group,parent,name,axis,energy,color,receiver):
    data=bpy.data.lights.new(name,'SUN')
    data.angle=radians(.61)
    data.energy=energy
    data.color=color
    ob=bpy.data.objects.new(name,data)
    group.objects.link(ob)
    ob.parent=parent
    ob.rotation_euler=(-V(axis)).to_track_quat('-Z','Y').to_euler()
    ob.light_linking.receiver_collection=receiver
    return ob


def window():
    """窓の外から見た油膜の弱い色。影レイは無色のまま通す。"""
    m,s,out=material('Viewport | laminated silica')
    tx=s.node('TexCoord').outputs['Object']
    glass=s.node('BsdfAnisotropic')
    p=s.vec('MULTIPLY',tx,(.098,1.,.841))
    fleck=s.range(s.noise(p,319.,3,.59),.646,.79)
    wipe=s.range(s.noise(p,7.,5,.685),.31,.694)
    s.set(glass,Color=(.797,.926,1.),Roughness=s.add(s.add(.043,s.mul(wipe,.036)),s.mul(fleck,.18)))
    weight=s.value('Reflection',0.)
    tint=s.value('Absorption',0.)
    clear=s.node('BsdfTransparent',s.mix(tint,(1.,1.,1.),(.856,.926,.953)))
    reflection=s.mul(s.node('Fresnel',1.46).outputs[0],weight)
    coat=s.node('MixShader',reflection,clear.outputs[0],glass.outputs[0])
    s.out(out,'Surface',s.node('MixShader',s.node('LightPath').outputs['Is Shadow Ray'],
                             coat.outputs[0],s.node('BsdfTransparent').outputs[0]).outputs[0])
    return m,weight,tint


def console():
    """実際の計器面に左右非対称な目盛と軌道円を置く。金面上の座標は追跡に任せる。"""
    m,s,out=material('Approach guidance | instrumentation')
    w,h=1024,512
    y,x=np.ogrid[:h,:w]
    x=(x+.5)/w
    y=(y+.5)/h
    # 元の表示面は横長1枚ではなく、同じ幅の隙間を挟んだ縦長2枚。
    # 左の円は画素数でなく、実寸の縦横比で描いて外周までガラス内に置く。
    scope=(x-1./6.)*3.
    elev=(y-.56)*.235306/.143089
    r=np.hypot(scope,elev)
    a=np.arctan2(elev,scope)
    panel=np.ones((h,w,4),dtype='f')
    rgb=panel[:,:,:3]
    rgb[:]=(.006,.032,.052)
    rgb+=np.expand_dims((r<.345)*np.where(y<.463,.075,.224),axis=-1)*[.029,.75,1.]
    def mark(region,color):
        rgb[np.broadcast_to(region,(h,w))]=color
    mark(((x*45)%1<.038)|((y*26)%1<.034),(.024,.118,.15))
    mark((r>.377)&(r<.395),(.079,1.574,2.474))
    mark((r>.303)&(r<.372)&((a*9.55)%1<.17),(.264,1.957,2.72))
    mark((abs(elev)<.016)&(r<.312),(.679,2.586,3.19))
    mark((abs(scope)<.014)&(r<.182),(.674,2.64,3.69))
    mark((abs(scope)<.31)&(y>.135)&(y<.183)&((x*43.7)%1<.67),(.188,.782,1.64))
    mark((abs(scope+.257)<.043)&(abs(y-.851)<.018),(1.756,.784,.191))
    idx=(x-.697)*34.
    mark((x>.697)&(x<.968)&(idx%1<.657)&(y>.197)&(y<.57+.085*np.sin(idx*1.408)),(.122,1.74,2.16))
    mark((x>.692)&(x<.873)&(abs(y-.819)<.038),(3.62,1.064,.103))
    mark((abs(x-.932)<.034)&(abs(y-.819)<.033),(.078,1.651,2.146))
    mark(((3.*x)%1<.057)|((3.*x)%1>.943)|(y<.05)|(y>.95),(.003,.004,.005))
    cool=rgb[:,:,2]>rgb[:,:,0]
    rgb[cool]*=[1.27,.543,2.37]
    image=bpy.data.images.new('AURORA | flight director',width=w,height=h,float_buffer=True)
    image.pixels.foreach_set(panel.ravel())
    tex=s.node('TexImage',s.node('TexCoord').outputs['Generated'])
    tex.image=image
    bs=s.node('BsdfPrincipled')
    s.set(bs,Base_Color=(.015,.026,.047),Metallic=.62,Roughness=.286,
          Emission_Color=tex.outputs[0],Emission_Strength=3.4,Coat_Weight=.7,Coat_Roughness=.136)
    s.out(out,'Surface',bs.outputs[0])
    return m


def rig(ship,route):
    rig=next(o for o in ship['S07 Pilot'].children_recursive if o.type=='ARMATURE')
    base=ship[ROOT].matrix_world.normalized().inverted()@rig.matrix_world
    bones=rig.pose.bones
    bn=[bones['mixamorig:'+k] for k in ('Neck','Head')]
    frames=[(base@b.bone.matrix_local).to_quaternion() for b in bn]
    for n in range(94,339):
        q=ORBIT.inverted()@route.head(n)[1]
        drive=Q(Z,radians(18))@q@Q(Z,-pi/2)
        if drive.w<0.:
            drive.negate()
        for b,r,amount in zip(bn,frames,(.58,.42)):
            b.rotation_mode='QUATERNION'
            key(b,240+n,rotation_quaternion=r.inverted()@Q().slerp(drive,amount)@r)
    linear(rig)
    return rig


def cockpit_lights(group,root):
    return [
        lamp(group,root,'Port | canopy cove',4.91,(1.,.536,.231),
             (.411,14.827,1.077),(-.054,13.424,.816),.311,.062,spec=.13),
        lamp(group,root,'Starboard | sill',4.33,(.231,.627,1.),
             (.77,14.95,.314),(.926,14.192,.584),.185,.074,spec=.12),
        lamp(group,root,'Canopy top | tungsten',2.74,(1.,.518,.212),
             (.45,15.013,1.076),(.17,14.56,.363),.286,.038,spec=.52),
        lamp(group,root,'Pilot | guidance return',2.14,(.104,.613,1.),
             (.28,15.292,.17),(.23,14.6,.64),.356,.196,spec=.083),
        lamp(group,root,'Canopy rear | cyan',8.41,(.079,.714,1.),
             (-.467,14.321,.774),(.25,14.607,.507),.081,.43,spec=.391),
        lamp(group,root,'Cabin | side return',1.18,(.412,.653,1.),
             (.887,14.54,.49),(.232,14.77,.427),.25,.064,spec=.114)]


def flight_materials(ship):
    for m in {slot.material for o in ship.values() for slot in o.material_slots if slot.material}:
        if m.name.startswith(('tripo_mat','AUR_silver','AUR_thrust','AUR_collar','Wing alloy','Cabin deck')):
            look.weather(m)
            for a in m.node_tree.nodes:
                if a.type=='BUMP' and abs(a.inputs['Distance'].default_value-.00019)<1.e-6:
                    a.inputs['Distance'].default_value*=SCALE
    mat=ship['AUR_thrust_plate'].active_material
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(.48,.4,.31,1.)
    bs.inputs['Roughness'].default_value=.32
    ship['AUR_console_screen'].data.materials[0]=console()
    m,w,t=window()
    for name,o in ship.items():
        if name.startswith('AUR_glass_'):
            o.data.materials[0]=m
    return w,t


class Ship:
    def __init__(self,moon,route,cargo,group):
        from thrusters import Engines
        self.route=route
        self.group=group
        self.items=cargo
        self.root=root=cargo[ROOT]
        self.pilot=rig(cargo,route)
        self.controls=flight_materials(cargo)
        cabin.hinge(cargo,group,root)
        self.leds=cabin.strips(cargo,group,root)
        self.lights=cockpit_lights(group,root)
        self.engines=Engines(group,root,cargo)
        self.lamps=[]
        for k,o in cargo.items():
            if k.startswith(('nav_','strobe_')):
                bs=next(b for b in o.active_material.node_tree.nodes if b.type=='BSDF_PRINCIPLED')
                self.lamps.append((k,bs.inputs['Emission Strength']))
        for name in ['AUR_console_screen','Display rail 0']:
            p=next(x for x in cargo[name].active_material.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
            self.leds.append((p.inputs['Emission Strength'],float(p.inputs['Emission Strength'].default_value)))
        self.room_receivers=rec=bpy.data.collections.new('Vessel | receivers')
        for k,o in cargo.items():
            if o.type=='MESH' and k not in ('Mars','Mars_atmosphere','title'):
                rec.objects.link(o)
        self.bounce=[
            lamp(group,root,'Ferric sky',1.69e5,(1.,.349,.121),(58.,165.,34.),(0.,0.,0.),128.,65.,spec=.229),
            lamp(group,root,'Antisolar',1.18e5,(.344,.528,1.),(77.,-115.,34.),(0.,0.,0.),97.,26.,spec=.19)]
        for o in self.bounce:
            o.light_linking.receiver_collection=rec
        self.fill=sunlight(group,root,'Wake',(-.55,-.716,.24),2.051,(1.,.489,.229),rec)
        root.parent=moon.root
        root.rotation_quaternion=ORBIT
        for n in range(94,COUNT+4):
            key(root,240+n,location=route.ship(n))
        linear(root)
        bpy.context.view_layer.update()
        self.solids=list(rec.objects)
        self.bounds=shell_bounds(root,self.solids)
        self.cabin=[x for x in cargo['S07 Pilot'].children_recursive if x.type=='MESH']
        self.extremes=self.bounds.max(axis=1)[:,1]*root.scale.x

    def update(self,sc,n,full,debug):
        weight,tint=self.controls
        weight.default_value=.442*curve(n,169.,48.)
        tint.default_value=.75*curve(n,163.,38.)
        for k,socket in self.lamps:
            v=max(0.,min(1.,abs((n%45)-23.)*.25))
            socket.default_value=(22.*(1.-curve(v,0.,1.))) if 'strobe' in k else 2.47
        for o in self.lights:
            o.hide_viewport=o.hide_render=debug=='dark'
        for socket,level in self.leds:
            socket.default_value=0. if debug=='dark' else level
        panel,energy=self.leds[-2]
        panel.default_value=0. if debug in ('panel','dark') else energy
        self.fill.data.energy=1.44*curve(n,175.,91.)
        for o,power in zip(self.bounce,(1.69e5,1.18e5)):
            o.data.energy=.634*power*SCALE**2*curve(n,193.,73.)
        m=self.root.matrix_world.inverted()@sc.camera.matrix_world
        hits=frustum(m.normalized(),sc.camera.data.lens,self.bounds,.383)
        culled=secondary=0
        for o,visible,y in zip(self.solids,hits,self.extremes,strict=True):
            # 即時に寄与し得る反射、操縦士、点光源の影は常に使う。
            primary=bool(full or visible or o in self.cabin)
            drop=bool(not primary and y<10.7 and n<=238)
            o.hide_viewport=o.hide_render=drop
            o.visible_camera=primary
            culled+=int(drop)
            secondary+=int(not primary and not drop)
        fire=self.engines.update(n,n>=243 or full,debug=='cold')
        return dict(excluded=culled,secondary=secondary,total=len(hits),jets=fire,
                    window=weight.default_value,instruments=panel.default_value)
