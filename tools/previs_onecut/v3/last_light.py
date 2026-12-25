"""前作と同じ火星の経度・字形を機体方向へ回し、月面からの移行を線形光で撮影する。"""
import bpy
import numpy as np
from math import cos,pi
from mathutils import Vector as V,Quaternion as Q,Matrix as M
from orbital_path import CENTER,ORBIT,TITLE,COUNT,Z
from flight import key,curve,SKY
from moon_path import SCALE
from materials import Shader,material
from lunar_stage import galaxy

# 太陽方向を船体座標・火星固有座標の両方に登録。
DAY=V((.674,-.502,.583)).normalized()
START=109
SPAN=47


def title(o,sc):
    """梱包版の字形を正投影に相当する焦点追従板へ。反射・照明からは除外する。"""
    cam=sc.camera
    o.parent=cam
    o.matrix_parent_inverse=M.Identity(4)
    o.rotation_mode='QUATERNION'
    o.rotation_quaternion=Q()
    o.visible_diffuse=o.visible_glossy=o.visible_shadow=False
    o.visible_transmission=o.visible_volume_scatter=False
    box=np.array(o.bound_box)
    w=box[:,0].max()-box[:,0].min()
    o.data.transform(M.Translation(-V((box.min(axis=0)+box.max(axis=0))*.5)))
    o.data.update()
    m,s,out=material('Letterpress | ivory')
    alpha=s.value('Title',0.)
    tr=s.node('BsdfTransparent',s.calc('SUBTRACT',1.,alpha))
    ink=s.node('Emission',(1.,.871,.638),s.mul(alpha,2.27))
    s.out(out,'Surface',s.node('AddShader',tr.outputs[0],ink.outputs[0]).outputs[0])
    o.data.materials[0]=m
    return alpha,w


class Mars:
    def __init__(self,sc,moon,route,ship,mapping):
        bodies=self.bodies=[ship.items[k] for k in ('Mars','Mars_atmosphere')]
        self.center=route.root+ORBIT@CENTER
        for o in bodies:
            o.parent=moon.root
            o.location=self.center
            o.rotation_mode='QUATERNION'
            o.rotation_quaternion=ORBIT@mapping
            o.scale=(1.,1.,1.)
            o.visible_shadow=False
        for n in bodies[0].active_material.node_tree.nodes:
            if n.type=='MIX':
                n.inputs['Factor'].default_value=.43
            if n.type=='NORMAL_MAP':
                n.inputs['Strength'].default_value=.34
            if n.type=='HUE_SAT':
                n.inputs['Saturation'].default_value=.873
        for n in bodies[1].active_material.node_tree.nodes:
            if n.type=='EMISSION':
                n.inputs['Strength'].default_value=1.34
                n.inputs['Color'].default_value=(1.,.513,.254,1.)
            if n.type=='VECT_MATH' and n.operation=='DOT_PRODUCT':
                n.inputs[1].default_value=mapping.inverted()@DAY
        self.sky=galaxy(route.spin@ORBIT@mapping,*SKY,1959)
        self.letters=ship.items['title']
        self.alpha,self.width=title(self.letters,sc)

    def update(self,n,cam,full,skip):
        seen=bool(n>=293 or full)
        for o in self.bodies:
            # 機内から別の窓を通って映り込むため、画面に入る前から二次光線を通す。
            o.visible_camera=seen
        title=curve(n,*TITLE)
        self.alpha.default_value=title
        self.letters.hide_render=self.letters.hide_viewport=n<=TITLE[0] or skip
        z=80.*SCALE
        factor=z*36./cam.data.lens
        self.letters.scale=(factor*.386/self.width,)*3
        self.letters.location=(0.,factor*.0206,-z)
        return dict(planet=seen,planet_reflection=True,title=title,far=cam.data.clip_end)


def aperture_layers(sc,moon,ship,head,sky):
    # 画面内で同じ位置を占める共通の金面、殻、太陽、首の親だけは両方の光路で使う。
    common=bpy.data.collections.new('One pressure helmet')
    sc.collection.children.link(common)
    for o in [moon.root,head,*head.children_recursive,moon.sun]:
        moon.set.objects.unlink(o)
        common.objects.link(o)
    moon.sun.light_linking.receiver_collection=None
    ground=sc.view_layers[0]
    cabin=sc.view_layers.new('AURORA | cabin')
    cabin.world_override=sky
    ground.layer_collection.children[ship.group.name].exclude=True
    cabin.layer_collection.children[moon.set.name].exclude=True
    # 最初のレイヤーには殻と月面、第2には同じ殻と計器・窓が存在する。
    return ground,cabin


class OpticalPrint:
    def __init__(self,sc,layers):
        self.ground,self.cabin=layers
        self.tree=tree=sc.compositing_node_group
        glare=next(n for n in tree.nodes if n.bl_idname=='CompositorNodeGlare')
        self.inlet=glare.inputs[0]
        old=self.inlet.links[0].from_node
        old.layer=self.ground.name
        new=tree.nodes.new('CompositorNodeRLayers')
        new.layer=self.cabin.name
        self.channel=[x.outputs['Image'] for x in (old,new)]
        self.add=tree.nodes.new('ShaderNodeMix')
        self.add.data_type='RGBA'
        for i,source in enumerate(self.channel):
            tree.links.new(source,self.add.inputs[6+i])
        self.phase=None
        out=next(n for n in tree.nodes if n.bl_idname=='NodeGroupOutput')
        self.fall=tree.nodes.new('ShaderNodeMix')
        self.fall.data_type='RGBA'
        self.fall.inputs[7].default_value=(0.,0.,0.,1.)
        tree.links.new(out.inputs[0].links[0].from_socket,self.fall.inputs[6])
        tree.links.new(self.fall.outputs[2],out.inputs[0])

    def update(self,n,debug=''):
        # 一度だけグレア、粒状感、AgXを適用。乗り換え中に限り両光路を評価する。
        value=curve(n,START,SPAN)
        if debug in ('moon','cabin'):
            value=float(debug=='cabin')
        phase=0 if value==0. else 1 if value==1. else 2
        if self.phase!=phase:
            self.ground.use=phase!=1
            self.cabin.use=phase!=0
            self.tree.links.new((self.channel+[self.add.outputs[2]])[phase],self.inlet)
            self.phase=phase
        self.add.inputs[0].default_value=value
        # 最後の1枚のみ完全な黒。末尾を複製せず、カメラと船は露光中も動かし続ける。
        fade=min(1.,max(0.,(n-573.)/27.))
        self.fall.inputs[0].default_value=.5-.5*cos(fade*pi)
        return value
