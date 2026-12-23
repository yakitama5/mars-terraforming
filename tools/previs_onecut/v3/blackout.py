"""排気の奥で重なる煤の層。撮影領域の外光と背景を分けて減衰させる。"""
import bpy
import json
from materials import Shader,material
from flight import curve,key
from camera_path import linear
from boil_grid import directory


def void():
    world=bpy.data.worlds.new('Light cutoff inside exhaust')
    world.use_nodes=True
    world.node_tree.nodes.get('Background').inputs[1].default_value=0.
    return world


def fading(sky):
    s=Shader(sky.node_tree)
    output=next(n for n in s.tree.nodes if n.type=='OUTPUT_WORLD')
    src=output.inputs[0].links[0].from_socket
    light=s.value('Daylight in the plume',1.)
    s.out(output,0,s.node('MixShader',light,s.node('Background',(0.,0.,0.),0.).outputs[0],src).outputs[0])
    return light


class Daylight:
    def __init__(self,sc,cape):
        self.sc=sc
        self.sky=cape.sky
        self.light=fading(cape.sky)
        self.dark=void()
        self.sun=[(o.data,o.data.energy) for o in sc.objects if o.type=='LIGHT' and o.data.type=='SUN']
        self.site=group=bpy.data.collections.new('Launch hardware inside eclipse')
        for item in list(sc.collection.children):
            group.children.link(item)
            sc.collection.children.unlink(item)
        for o in list(sc.collection.objects):
            if o!=sc.camera:
                group.objects.link(o)
                sc.collection.objects.unlink(o)
        sc.collection.children.link(group)
        # 外板や塩霧のシェーダーが含む微小な自己発光は見た目と反射に限る。
        # 数十万枚の三角面を直接照明の抽選に混ぜない。
        # 途中で切り替えるとCyclesの永続キャッシュに古い抽選表が残る。
        # 入口と再開で必ず同じ条件になるよう、最初の同期の前に一度だけ設定。
        for material in {slot.material for obj in group.all_objects
                         for slot in obj.material_slots if slot.material}:
            material.cycles.emission_sampling='NONE'

    def update(self,n,control):
        opaque=n>=358 and not control
        factor=1.-curve(n,344.,13.)
        for sun,base in self.sun:
            sun.energy=factor*base
        self.light.default_value=factor
        self.site.hide_render=opaque
        self.sc.world=self.dark if n>=357 else self.sky
        return dict(occluded=opaque,external=factor)


def slab(sc,root):
    # 体積の奥の境界が焦点面に重ならないよう、格子の奥から約2mの積分距離を確保。
    points=[(x,y,z) for z in (-9.76,-7.72) for y in (-11.,11.) for x in (-15.,15.)]
    faces=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
    data=bpy.data.meshes.new('Far density bounds')
    data.from_pydata(points,[],faces)
    data.update()
    o=bpy.data.objects.new('Far extinction',data)
    sc.collection.objects.link(o)
    o.parent=root
    m,s,out=material('Deep absorption')
    vol=s.node('VolumeAbsorption')
    density=s.value('Extinction',0.)
    s.set(vol,Color=(.095,.073,.067),Density=density)
    s.out(out,'Volume',vol.outputs[0])
    data.materials.append(m)
    return o,density


class Eddy:
    def __init__(self,sc,root,offset):
        paths=[directory()/(name+'.vdb') for name in ('carbon','shreds')]
        self.inputs=[p for field in paths for p in (field,field.with_suffix('.json'))]
        m,s,out=material('Cool rolling edge')
        vol=s.node('VolumePrincipled')
        vol.inputs['Density Attribute'].default_value=''
        s.out(out,'Volume',vol.outputs[0])
        d=s.node('Attribute',attribute_name='density').outputs['Fac']
        coord=s.node('TexCoord',object=root).outputs['Object']
        self.mass=s.value('Backdraft',0.)
        self.age=s.value('Time of flight',0.)
        point=s.plus(coord,s.scale((.742,-1.19,-.527),self.age))
        curl=s.noise(point,3.41,5,.713,.541)
        shadow=s.range(s.add(curl,s.mul(.151,d)),.469,.658,.106,2.231)
        dye=s.plus((.048,.055,.081),s.scale((.419,.424,.446),s.range(curl,.41,.61)))
        s.set(vol,Color=dye,Density=s.mul(d,s.mul(self.mass,shadow)),Anisotropy=.095)
        self.far,self.depth=slab(sc,root)
        self.layers=[]
        for i,path in enumerate(paths):
            data=bpy.data.volumes.new('Broken carbon '+str(i))
            data.filepath=str(path)
            data.render.space='WORLD'
            data.render.step_size=.357
            data.grids.load()
            if 'density' not in {g.name for g in data.grids}:
                raise ValueError(path)
            obj=bpy.data.objects.new('Overturn '+str(i),data)
            sc.collection.objects.link(obj)
            obj.parent=root
            self.layers.append(obj)
            data.materials.append(m)
            shape=json.loads(path.with_suffix('.json').read_text())['shape']
            for n in range(335,395):
                t=(n-360.)/30.
                flow=curve(n,364,22)
                if i==0:
                    centre=(1.296-1.21*t-4.96*flow,.861+.561*t+1.08*flow,-3.685+.361*t)
                    width=(1.39,1.045,1.341)
                else:
                    centre=(.611-.779*t-5.05*flow,.295+.91*t+1.21*flow,-3.42+.164*t)
                    width=(.959,.836,.783)
                key(obj,n-offset,location=centre,rotation_euler=(.424+t*.611,-.61*t,1.27*i+.66*t),
                    scale=tuple(2*w*(1.+.25*t)/u for w,u in zip(width,shape)))
            linear(obj)

    def update(self,n):
        late=1.-curve(n,364.,19.)
        den=curve(n,342.,14.)*late
        self.age.default_value=(n-360.)/30.
        self.mass.default_value=4.97*den
        self.depth.default_value=7.2*curve(n,344.,13.)*(1.-curve(n,365.,16.))
        self.far.hide_render=self.far.hide_viewport=self.depth.default_value<=.000001
        for o in self.layers:
            o.hide_render=o.hide_viewport=den<=.00001
        return dict(eddy=den,extinction=self.depth.default_value)
