"""夕暮れの地球から切り離した月面。星の光は視線と鏡面に限り、真空に空気の散乱は置かない。"""
import hashlib
import math
import bpy
import numpy as np
from mathutils import Vector
import look
import pennant
import gauntlet
import eva
import regolith
import lunar_dust
from moon_path import SCALE,SUN,inverse
from materials import Shader
from flight import curve,axis
from mare import Field,LM

ENV=dict(azimuth=-19.5,elevation=9.1,roll=20.,intensity=.109,seed=1959)
POWER=7.247


def prepare(sc):
    old=[o for o in sc.objects if o.name.startswith(('Ejecta ','Vapor ','Mare ','Dust '))]
    for o in sc.objects:
        if o.parent is None and o.name.startswith(('p2_09','p2_10','p2_11','p2_12','p2_13')):
            old.extend([o,*o.children_recursive])
    bpy.data.batch_remove(old)
    bpy.context.view_layer.update()
    return sc


def galaxy(rotation,azimuth,elevation,roll,intensity,seed):
    from math import radians,cos,sin
    w=bpy.data.worlds.new('EVA | ESO S. Brunier')
    w.use_nodes=True
    s=Shader(w.node_tree)
    bg=next(n for n in s.tree.nodes if n.type=='BACKGROUND')
    coord=s.node('TexCoord').outputs['Generated']
    f=axis(azimuth,elevation)
    right=Vector((cos(radians(azimuth)),-sin(radians(azimuth)),0))
    u=right*cos(radians(roll))+right.cross(f)*sin(radians(roll))
    normal=u.cross(f)
    proj=s.node('CombineXYZ',*[s.vec('DOT_PRODUCT',coord,rotation@v)
                                for v in (f,-u,normal)]).outputs[0]
    sky=s.node('TexEnvironment',proj)
    sky.image=bpy.data.images.load(str(look.SKY),check_existing=True)
    color=s.vec('MULTIPLY',sky.outputs[0],(.687*intensity,.853*intensity,1.048*intensity))
    for i,(count,width,power) in enumerate(((53.,.0714,3.8),(119.,.114,1.67),(217.,.18,.718))):
        cells=s.node('TexVoronoi')
        s.set(cells,Vector=s.plus(proj,((seed%37)*.067,-.846,i*.681)),Scale=count,Randomness=1.)
        core=s.range(cells.outputs['Distance'],.002,width,1.,0.)
        star=s.node('SeparateXYZ',cells.outputs['Color'])
        temp=s.mix(star.outputs[1],(.417,.693,1.),(1.,.848,.728))
        energy=s.mul(s.range(star.outputs[0],.61,.997,.000671,power*.458),core)
        color=s.plus(color,s.scale(temp,energy))
    rays=s.node('LightPath').outputs
    eye=s.calc('MAXIMUM',rays['Is Camera Ray'],rays['Is Glossy Ray'])
    s.set(bg,Color=s.plus(color,(.00069,.00102,.00268)),Strength=eye)
    w.cycles.sampling_method='NONE'
    return w


def earth_light(earth,spin):
    earth.location=(24.,300.,48.5)
    earth.rotation_euler.z=math.radians(19.)
    material=earth.data.materials[0]
    s=Shader(material.node_tree)
    day=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    view=s.node('NewGeometry').outputs
    f=s.vec('DOT_PRODUCT',view['Normal'],spin@(-Vector(SUN).normalized()))
    grazing=s.range(s.vec('DOT_PRODUCT',view['Normal'],view['Incoming']),.032,.66,1.,0.)
    cloud=day.inputs['Base Color'].links[0].from_socket
    s.set(day,Emission_Strength=s.mul(s.range(f,-.15,.45,.025,.784),grazing),
          Emission_Color=(.174,.565,1.),Base_Color=s.vec('MULTIPLY',cloud,(1.1,1.39,1.89)),Roughness=.49)
    earth.visible_shadow=False


def mat(o):
    return [list(row) for row in o]


def frustum(camera,lens,bbox,margin):
    view=np.asarray(camera)
    d=(bbox-view[:3,3])@view[:3,:3]
    z=-d[:,:,2]
    xy=z*18./lens
    return ((z.max(1)>-margin)&((xy-d[:,:,0]).max(1)>-margin)&
            ((xy+d[:,:,0]).max(1)>-margin)&((.564*xy-d[:,:,1]).max(1)>-margin)&
            ((.564*xy+d[:,:,1]).max(1)>-margin))


def shell_bounds(root,obs):
    inv=root.matrix_world.inverted()
    return np.array([[tuple(inv@o.matrix_world@Vector(c)) for c in o.bound_box] for o in obs])


class Moon:
    def __init__(self,sc,origin,spin):
        self.sc=sc
        self.flag,self.inputs=pennant.load(sc,SCALE)
        self.rays=eva.equipment(sc,SCALE)
        self.wrist=pennant.crew(sc)
        gauntlet.shape(sc)
        earth=self.earth=sc.objects['Distant Earth']
        sun=self.sun=sc.objects['Lunar noon']
        sun.rotation_euler=Vector(SUN).to_track_quat('-Z','Y').to_euler()
        sun.data.energy=POWER
        sun.data.angle=math.radians(.53)
        sun.data.color=(1.,.988,.966)
        earth_light(earth,spin)
        self.sky=galaxy(spin,**ENV)
        self.lm=lm=sc.objects['LM']
        lm.location=(*LM,.017)
        # 脚皿の最低点を合わせ、以前探針だけに施された深さ補正を元に戻す。
        me=sc.objects['Strut 1'].data
        p=eva.raw(me)
        u=np.clip((p[:,0]-.83)/.40,0.,1.)
        p[:,2]+=.14*(u*u*(3.-2.*u))*(p[:,2]<.16)
        me.vertices.foreach_set('co',p.ravel())
        me.update()
        self.root=root=regolith.attach(sc,None,None,'Mare | surveyed reference')
        root.location=origin
        root.rotation_mode='QUATERNION'
        root.rotation_quaternion=spin
        root.scale=(SCALE,)*3
        for item in [sun,earth,lm,*[sc.objects[name] for name in eva.CREW]]:
            item.parent=root
        self.field=field=Field()
        self.tiles=regolith.terrain(sc,root,field)
        self.stones=regolith.rocks(sc,root,field,[o for o in sc.objects if o.name.startswith('Basalt ')])
        grain=regolith.ejecta_shader()
        self.small=regolith.static(sc,root,field)
        self.throw=lunar_dust.Throw(sc,root,field,grain)
        self.set=group=bpy.data.collections.new('Mare interior')
        sc.collection.children.link(group)
        self.stage=[root,*root.children_recursive]
        for o in self.stage:
            for col in list(o.users_collection):
                col.objects.unlink(o)
            group.objects.link(o)
            for slot in o.material_slots:
                if slot.material:
                    slot.material.cycles.emission_sampling='NONE'
        # 月の日光が発射台座標の奥にある煤を再点灯しないよう受光面を分ける。
        sun.light_linking.receiver_collection=group
        bpy.context.view_layer.update()
        self.bodies=self.tiles+self.stones+self.small
        bounds=shell_bounds(root,self.bodies)
        shadows=bounds+np.maximum(0.,bounds[:,:,2:3])*np.array(SUN)[None,None,:]/-SUN[2]
        self.bounds=np.concatenate((bounds,shadows),axis=1)
        self.margin=np.r_[np.full(len(self.tiles),.456),np.full(len(self.stones),.136),
                          np.full(len(self.small),.238)]
        self.lander=[o for o in lm.children_recursive if o.type=='MESH']
        self.lander_bounds=shell_bounds(root,self.lander)
        self.earth_bounds=shell_bounds(root,[earth])
        self.pilot=[o for k in (eva.SUIT,eva.HEAD) for o in sc.objects[k].children_recursive if o.type=='MESH']
        self.ground_hash=hashlib.sha256(field.settled.tobytes()).hexdigest()

    def update(self,n,inspect=False):
        sc=self.sc
        visible=n>=4
        self.set.hide_render=not visible
        self.sun.data.energy=POWER*curve(n,4,12)
        self.sun.hide_viewport=self.sun.hide_render=not visible
        cam=inverse(self.root,sc.camera.matrix_world)
        lens=sc.camera.data.lens
        hits=frustum(cam,lens,self.bounds,self.margin)
        # 宇宙服が近づいたら、反射する地平線と周囲の石は鏡面・間接光専用に保持。
        reflection=n>=74 or inspect
        off,secondary=0,0
        for i,o in enumerate(self.bodies):
            needed=hits[i] or inspect
            direct=bool(needed and visible)
            indirect=reflection and (i<len(self.tiles) or i>=len(self.tiles)+len(self.stones)
                                   or max(abs(o.location.x),abs(o.location.y))<15.)
            offscreen=not (direct or indirect)
            o.hide_viewport=o.hide_render=offscreen
            o.visible_camera=direct
            off+=int(offscreen)
            secondary+=int(indirect and not direct)
        day=bool(frustum(cam,lens,self.earth_bounds,2.).any())
        self.earth.hide_render=self.earth.hide_viewport=not (day or reflection)
        self.earth.visible_camera=day or inspect
        see_lm=bool(frustum(cam,lens,self.lander_bounds,.65).any())
        for o in self.lander:
            o.hide_render=o.hide_viewport=not (see_lm or reflection)
            o.visible_camera=see_lm or inspect
        for o in self.pilot:
            o.hide_render=o.hide_viewport=n<4 and not inspect
            o.visible_camera=n>=121 or inspect
        # 竿の投影より先に、布の落とす影が画面に入る。
        self.flag.hide_render=self.flag.hide_viewport=n<4 and not inspect
        cloud=self.throw.show(n,sc.frame_current)
        return dict(excluded=off,secondary=secondary,tiles=len(self.tiles),samples=len(hits),
                    earth=day,lander=see_lm,particles=cloud,lighting=self.sun.data.energy)

    def state(self):
        sc=self.sc
        all_items=[sc.objects[name] for name in (eva.SUIT,eva.HEAD,eva.GLASS,eva.SHELL,
                   eva.POST,eva.BODY,'Armature')]+[self.flag,self.earth,self.lm,self.sun]
        arm=sc.objects['Armature']
        return dict(origin=list(self.root.location),spin=list(self.root.rotation_quaternion),
                    scale=SCALE,sun=SUN,energy=POWER,angle=self.sun.data.angle,env=ENV,
                    datum=mat(self.root.matrix_world),soil_sha256=self.ground_hash,
                    planted=[0.,0.,-.22],particles=lunar_dust.COUNT,helmet=self.rays,
                    bodies={o.name:mat(o.matrix_world) for o in all_items},
                    bones={b.name:mat(b.matrix) for b in arm.pose.bones})
