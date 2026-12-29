"""承認済みの世界の材質と光。新しい足場ごとに生じる倒伏、土煙、砂利。"""
import sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'v3'),str(HERE.parents[1])]
from runners import *
import render
sc=bpy.context.scene
render.metal(sc)
folder=OUT/'motion01'
import look,fields
from v4.s02_skies import place_volume,render_window
import huntqa

def environment(sc):
    # v3/hunt.py の空・火星・透過光と題字の処理。
    from flight import SKY
    look.sky(sc,*SKY)
    for n in sc.world.node_tree.nodes:
        if n.type=='VALTORGB' and len(n.color_ramp.elements)==13 and abs(n.color_ramp.elements[1].position-.281)<.01:
            for stop,pos in zip(list(n.color_ramp.elements),[0,.062,.106,.15,.205,.265,.328,.407,.51,.626,.75,.888,1]):
                stop.position=pos
    # 火星本体を光輪に引き渡すときは縁から連続的に薄くする。
    surf=bpy.data.materials['MARS_surface'].node_tree
    out=next(n for n in surf.nodes if n.type=='OUTPUT_MATERIAL')
    veil=surf.nodes.new('ShaderNodeMixShader')
    surf.links.new(out.inputs['Surface'].links[0].from_socket,veil.inputs[1])
    surf.links.new(surf.nodes.new('ShaderNodeBsdfTransparent').outputs[0],veil.inputs[2])
    surf.links.new(veil.outputs[0],out.inputs['Surface'])
    for f,alpha in [(128,0.),(145,.18),(161,1.)]:
        key(veil.inputs[0],f,default_value=alpha)
    for node in bpy.data.materials['MARS_surface'].node_tree.nodes:
        if node.type=='NORMAL_MAP':
            node.inputs['Strength'].default_value=.34
        elif node.type=='MIX' and node.data_type=='RGBA' and abs(node.inputs[0].default_value-.7)<.001:
            node.inputs[0].default_value=.43
        elif node.type=='HUE_SAT':
            node.inputs['Saturation'].default_value=.79
    for node in bpy.data.materials['MARS_atmo'].node_tree.nodes:
        if node.type=='EMISSION':
            node.inputs['Strength'].default_value=1.25
            node.inputs['Color'].default_value=(1,.67,.49,1)
    # 透過光を穂の裏に回し、地面の黒潰れを防ぐ。
    for mat in bpy.data.materials:
        if not mat.name.startswith('Grass •') or not mat.node_tree:
            continue
        tree=mat.node_tree
        output=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL').inputs[0]
        if not output.is_linked:
            continue
        mix=tree.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value=.34
        leaf=tree.nodes.new('ShaderNodeBsdfTranslucent')
        leaf.inputs['Color'].default_value=(.6,.48,.21,1)
        tree.links.new(output.links[0].from_socket,mix.inputs[1])
        tree.links.new(leaf.outputs[0],mix.inputs[2])
        tree.links.new(mix.outputs[0],output)
        bounce=tree.nodes.new('ShaderNodeEmission')
        bounce.inputs[0].default_value=(.52,.34,.13,1)
        bounce.inputs[1].default_value=.021
        add=tree.nodes.new('ShaderNodeAddShader')
        tree.links.new(mix.outputs[0],add.inputs[0])
        tree.links.new(bounce.outputs[0],add.inputs[1])
        tree.links.new(add.outputs[0],output)
    for mat in bpy.data.materials:
        if mat.name.startswith(('tripo_material_01a23564','tripo_material_01a2356b')):
            for n in mat.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED':
                    n.inputs['Specular IOR Level'].default_value=.16
                    n.inputs['Roughness'].default_value=.72
    for title in ('title_glow','title_shadow','ship_glint'):
        item=sc.objects.get(title)
        if item:
            item.animation_data_clear()
            item.hide_render=item.hide_viewport=True
    title=sc.objects.get('title')
    if title:
        title.scale*=.91
    sc.view_settings.view_transform='AgX'
    fields.scene_time([(f,451.92+(f-541)*.8) for f in (0,220,419,541,610,780)])
    hunt.COUNT=GUARD
    hunt.meadow(sc)
    def shift(owner,keep=None):
        if not owner.animation_data:return
        for c in curves(owner.animation_data.action):
            if keep and keep(c):continue
            for p in c.keyframe_points:
                if p.co.x<493:continue
                p.co.x-=22
                p.handle_left.x-=22
                p.handle_right.x-=22
            c.update()
    for i in range(4):
        grass=sc.objects[f'Steppe {i}']
        shift(grass)
        if i==0:shift(grass.data.shape_keys,lambda c:'Wind' in c.data_path)
    for name in ('Hoof • pale light rebounding off the patch','Under the mammoth • reflected straw and soil','Pursuit • meadow bounce under the belly'):
        shift(sc.objects[name].data)
    for o in sc.objects:
        if o.name.startswith(('Contact plume','Earth clast ','Crushed grass','Footstep ')) or (o.type=='VOLUME' and o.data.name.startswith('Dust •')):
            o.animation_data_clear()
            o.hide_render=o.hide_viewport=True


def dust(sc):
    rng=np.random.default_rng(51633)
    data=next(v for v in bpy.data.volumes if v.name.startswith('Dust • dense'))
    ref=bpy.data.objects.new('Grid extent',data)
    sc.collection.objects.link(ref)
    bpy.context.view_layer.update()
    bbox=np.array(ref.bound_box)
    center=Vector((bbox.min(axis=0)+bbox.max(axis=0))*.5)
    extent=Vector(np.ptp(bbox,axis=0))
    if min(extent)<=0:
        raise RuntimeError('土煙のVDBの範囲が不明')
    bpy.data.objects.remove(ref,do_unlink=True)
    stored=[]
    for obj in sc.objects:
        if obj.type in ('MESH','VOLUME') and not obj.hide_viewport:
            obj.hide_viewport=True
            stored.append(obj)
    strikes=[]
    for j in range(1,4):
        arm=sc.objects[f'Armature.{j:03}']
        for frame in arm['plant_contacts']:
            if not 564<=frame<=GUARD:
                continue
            sc.frame_set(int(frame),subframe=frame%1.)
            toe=min((stride.marker(arm,s) for s in stride.SIDES),key=lambda p:p.z)
            toe.z-=huntqa.ground(toe)
            before=arm.matrix_world@arm.pose.bones['Pelvis'].head
            sc.frame_set(int(frame)+2,subframe=frame%1.)
            heading=(arm.matrix_world@arm.pose.bones['Pelvis'].head)-before
            heading.z=0.
            strikes.append((j,frame,toe,heading.normalized()))
    tracks=json.loads((folder/'target.json').read_text())
    for i in range(4):
        for k in range(-2,13):
            f=STRIKE+(k+(STARTS[i]-20)/26)*PERIOD
            if not 501<=f<=GUARD:continue
            track=tracks[math.ceil((f-FIRST)*8)]
            point=Vector(track['limbs'][i]['position'])
            point.z-=ground(point)
            strikes.append((0,f,point,D))
    save(folder/'dust.json',[[j,f,list(p),list(d)]for j,f,p,d in strikes])
    # v3/hunt.py の土煙と土粒の外観を維持し、全てを新規の接地座標に置く。
    for obj in stored:
        obj.hide_viewport=False
    receivers=bpy.data.collections.get('Footfalls • raking light receivers')
    clod=sc.objects['Earth clast 0.452.0']
    for j,f,point,heading in sorted(strikes,key=lambda s:s[1]>END+3):
        label=f'Footstep {j} {f:.2f}'
        normal=Vector((-heading.y,heading.x,0))
        obj=bpy.data.objects.new(label,data)
        sc.collection.objects.link(obj)
        if receivers:
            receivers.objects.link(obj)
        obj.visible_shadow=False
        obj.rotation_euler.z=math.atan2(heading.y,heading.x)+rng.uniform(-.4,.4)
        render_window(obj,math.floor(f),math.ceil(f+17))
        drift=rng.uniform(-.4,.4)
        strength=rng.uniform(.79,1.15)
        print('KICK',j,f,list(point),list(heading),flush=True)
        for tick in (0,1,2,4,6,9,12,15,17):
            age=tick/30
            growth=(1-math.exp(-age*5.8))
            source=point-heading*(.067+age*.57)+normal*(age*drift)
            source.z+=.045+(.25+.095*strength)*growth
            dims=(.32+1.29*growth,.26+.53*growth,.18+.68*growth)
            if not j:
                dims=tuple(x*1.43 for x in dims)
                source.z+=.147*growth
            place_volume(obj,center,extent,source,dims)
            alpha=strength*(.55 if j else .76)*curve(tick,0,2)*(1-curve(tick,3,14))
            key(obj,f+tick,location=obj.location.copy(),scale=obj.scale.copy(),color=(1.,1.,1.,alpha))
        # 同じ衝撃から質量のある土粒は初速と重力で分離。地形に戻る直前に消える。
        for i in range(11 if j else 24):
            pebble=bpy.data.objects.new(label+f' grit {i}',clod.data)
            sc.collection.objects.link(pebble)
            if receivers:
                receivers.objects.link(pebble)
            velocity=-heading*rng.uniform(.45,2.6)+normal*rng.uniform(-.7,.7)
            velocity.z=rng.uniform(1.55,3.08)
            size=rng.uniform(.003,.013)
            spin=Vector(rng.uniform(-12,12,3))
            initial=point+normal*rng.uniform(-.04,.04)-heading*.12
            end=math.ceil(60*velocity.z/9.81)
            for t in range(end+1):
                age=t/30
                p=initial+velocity*age-Vector((0,0,4.905*age**2))
                s=size*min(1.,(end-t)*.61,t)
                key(pebble,f+t,location=p,rotation_euler=spin*age,scale=(s,.78*s,.71*s))
            render_window(pebble,math.floor(f),math.ceil(f+end))
    sc.frame_set(1)

environment(sc)
dust(sc)
for f in (1,200,280,300,321,341,349,360,370,421,541,560,590,692,720,755):
    sc.frame_set(f)
    c=sc.camera
    print('RAIL',f,list(c.matrix_world.translation),list(c.matrix_world.to_quaternion()@-U),c.data.lens,c.data.dof.focus_distance,c.data.dof.aperture_fstop,c.data.clip_start,c.data.clip_end,sc.view_settings.exposure,flush=True)
    print('ALIVE',f,[(o.name,o.hide_render)for o in [sc.objects[FUR].parent,*[x[2] for x in grip.actors(sc)]]],flush=True)
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'stage.blend'),compress=False)
