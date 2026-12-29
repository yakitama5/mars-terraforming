from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
"""同じレンズ、頭、殻、金面、日光を使い、地表と機内を線形で一度だけ混合する。"""
from animate07 import *
import lunar_stage,last_light,cabin
def ground_only(stage):
    sc=stage.sc
    root=stage.root
    group=bpy.data.collections.new('Mare | terrain and EVA')
    sc.collection.children.link(group)
    common={root,stage.head,*stage.head.children_recursive,stage.light,sc.camera}
    for obj in list(sc.objects):
        if obj in common:continue
        for c in list(obj.users_collection):
            if c.name in {sc.collection.name,*[o.name for o in sc.collection.children_recursive]}:
                c.objects.unlink(obj)
        group.objects.link(obj)
    return group
def optics(sc,lens,layers):
    tree=sc.compositing_node_group
    se=next(n for n in tree.nodes if n.bl_idname=='CompositorNodeRLayers')
    se.layer=layers[0].name
    pair=se.outputs['Image']
    socket=pair.links[0].to_socket
    assert socket.node.blend_type=='MULTIPLY'and abs(socket.node.inputs[7].default_value[0]-lunar.gate06.GAIN)<1e-6
    cabin=tree.nodes.new('CompositorNodeRLayers')
    cabin.layer=layers[1].name
    mix=tree.nodes.new('ShaderNodeMix')
    mix.data_type='RGBA'
    for i,source in enumerate((pair,cabin.outputs['Image'])):tree.links.new(source,mix.inputs[6+i])
    output=next(n for n in tree.nodes if n.bl_idname=='NodeGroupOutput')
    fade=tree.nodes.new('ShaderNodeMix')
    fade.data_type='RGBA'
    fade.inputs[7].default_value=(0,0,0,1)
    orig=output.inputs[0].links[0].from_socket
    tree.links.new(orig,fade.inputs[6])
    tree.links.new(fade.outputs[2],output.inputs[0])
    def adjust(f,mode='main'):
        weight=curve(f,69.,47.)
        if mode in ('moon','cabin'):weight=float(mode=='cabin')
        layers[0].use=weight<1
        layers[1].use=weight>0
        tree.links.new(pair if weight==0 else cabin.outputs['Image']if weight==1 else mix.outputs[2],socket)
        mix.inputs[0].default_value=weight
        factor=.5+.5*cos(math.pi*min(1,max(0,(f-533)/27.)))
        fade.inputs[0].default_value=1-factor
        sensor=lens.update(360+int(f),{'grainfree':'bare','ordinary':'ordinary'}.get(mode,'main'))
        return dict(weight=weight,fade=factor,sensor=sensor)
    return adjust
def solar(light,first,f):
    raw,color,power,angle=first
    if f<=34:
        light.rotation_euler=raw
        light.data.color=color
        light.data.energy=power
        light.data.angle=angle
    else:
        t=curve(f,34.,91.)
        q=curve(f,124.,161.)
        start=raw.to_matrix()@Z
        window=ORBIT@V((.791,.543,.389)).normalized()
        late=ORBIT@last_light.DAY
        ray=start.lerp(window,t).lerp(late,q).normalized()
        light.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
        light.data.color=V(color).lerp(V((1.,.601,.325)),t).lerp(V((1.,.836,.697)),q)
        light.data.energy=power-(2.97*t-.96*q)
        light.data.angle=radians(.53+t*.48-q*.36)
    return dict(axis=list(light.rotation_euler.to_matrix()@Z),color=list(light.data.color),power=light.data.energy,angle=light.data.angle)
class Stage:
    def __init__(self,folder,verify_guard=False,simple=False,proxy=False):
        self.folder=folder
        self.h,moon,self.sensor=load(folder)
        self.stage=moon
        self.sc=sc=moon.sc
        self.cam=sc.camera
        self.head=moon.head
        self.sun=light=moon.light
        self.initial=light.rotation_euler.copy(),list(light.data.color),light.data.energy,light.data.angle
        self.simple=simple;self.proxy=proxy
        if simple:
            self.layers=[sc.view_layers[0]]
            return
        self.route=route=Passage(self.h)
        camera(moon,route,folder)
        player(moon,route,folder)
        ground=ground_only(moon)
        info=read(CACHE/'input.json')
        cargo,group=shipkit.obtain(sc,ORBITAL,info['names'])
        self.ship=vehicle(moon,route,cargo,group)
        self.mars=last_light.Mars(sc,moon,route,self.ship,Q(info['rotation']))
        self.liner=cabin.sleeve(sc,group)
        self.layers=[sc.view_layers[0],sc.view_layers.new('AURORA | cabin')]
        a,b=self.layers
        b.world_override=self.mars.sky
        b.cycles.denoising_store_passes=True
        a.layer_collection.children[group.name].exclude=True
        b.layer_collection.children[ground.name].exclude=True
        sc.frame_set(0)
        self.primary=ground
        self.objects={v.name:sorted(o.name for o in v.objects)for v in self.layers}
        shared=set(self.objects[a.name])&set(self.objects[b.name])
        assert {moon.root.name,moon.head.name,light.name,self.cam.name,moon.glass.name,moon.shell.name}<=shared
        assert self.ship.root.name not in self.objects[a.name]and moon.body.name not in self.objects[b.name]
        seal(folder/'membership.json',dict(layers=self.objects,common=sorted(shared),receiver=sorted(o.name for o in self.ship.room_receivers.objects),
            original=info['names'],world=[sc.world.name,b.world_override.name]))
        if verify_guard:match(moon,self.sensor,self.h,folder,'loaded')
        if proxy:
            rd=sc.render
            rd.resolution_x,rd.resolution_y,rd.pixel_aspect_y=854,480,1281/1280
            self.sensor=lunar.gate06.Sensor(sc,HOME/'atmosphere01')
        self.adjust=optics(sc,self.sensor,self.layers)
        print('VERIFIED layers',list(map(len,self.objects.values())),sorted(shared)[:10],flush=True)
    def settle(self,f,second):
        bpy.context.window.view_layer=self.layers[int(second)]
        # 除外レイヤーから切り替えた直後の原本行列に、前の時刻が残ることがある。
        # グラフを先に起こし、検査・間引きに使う親も同じ評価時刻に合わせる。
        bpy.context.view_layer.update()
        for trial in range(3):
            self.sc.frame_set(math.floor(f),subframe=f%1)
            bpy.context.view_layer.update()
            dg=bpy.context.evaluated_depsgraph_get()
            watch=[self.cam,self.head]+([self.ship.root]if second else [])
            error=max(np.max(np.abs(np.array(o.matrix_world)-np.array(o.evaluated_get(dg).matrix_world)))for o in watch)
            if error<.00001:break
        else:raise RuntimeError(('原本と評価物の時刻差',f,error))
        if second:
            assert (self.ship.root.matrix_world.translation-self.route.ship(f+40)*S).length<.001,(f,self.ship.root.matrix_world.translation)
if __name__=='__main__':
    folder,args=start()
    take=Stage(folder,True)
    seal(folder/'scripts.json',code())

