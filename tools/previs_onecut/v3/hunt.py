"""草から追走へ。v2の接地と演技を同じ時間写像に通す。"""
import math
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from retime import curves
from flight import curve, key
import look
import stride

NEED_COAT=True
COUNT = 718
START = 454.
RAMP = 50.
END = 636.
SCALE = ((COUNT-1)*.8-(START-1)-RAMP/2)/(END-START-RAMP/2)


def frame(old):
    u = min(1.,max(0.,(old-START)/RAMP))
    integral = RAMP*(u**3-.5*u**4) + max(0.,old-START-RAMP)
    return 1+(old-1+(SCALE-1)*integral)*1.25


def clock(f):
    if f<=frame(START):
        return 1+(f-1)*.8
    if f>=frame(START+RAMP):
        return END + (f-COUNT)*.8/SCALE
    a,b = START,START+RAMP
    for _ in range(23):
        middle = (a+b)/2
        if frame(middle)<f:
            a = middle
        else:
            b = middle
    return (a+b)/2


def retime(scene):
    limit=int(scene.get('continue_to',COUNT))
    actors = {a.animation_data.action:a for a in scene.objects if a.type=='ARMATURE' and 'run_clock' in a}
    default_samples = [(f,clock(f)) for f in range(410,limit+5)]
    for action in list(bpy.data.actions):
        samples = default_samples
        if action in actors:
            samples=[(i*.5,stride.motion_clock(actors[action],i*.5)) for i in range(830,2*(limit+17)+1)]
        for fc in curves(action):
            keys = fc.keyframe_points
            if any(m.type=='CYCLES' for m in fc.modifiers):
                pairs = np.array([(f,fc.evaluate(old)) for f,old in samples],dtype='f')
                fc.modifiers.clear() if hasattr(fc.modifiers,'clear') else [fc.modifiers.remove(m) for m in list(fc.modifiers)]
                keys.clear()
                keys.add(len(samples))
                keys.foreach_set('co',pairs.ravel())
                for point in keys:
                    point.interpolation='LINEAR'
            else:
                for point in keys:
                    left,x,right=point.handle_left.x,point.co.x,point.handle_right.x
                    point.co.x=frame(x)
                    point.handle_left.x=frame(left)
                    point.handle_right.x=frame(right)
            fc.update()
    # 旧シーンには0.15まで狭めるアニメーションがある。全区間で180度シャッター。
    for layer in scene.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in list(bag.fcurves):
                    if fc.data_path in ('render.motion_blur_shutter','render.use_motion_blur'):
                        bag.fcurves.remove(fc)
    scene.render.use_motion_blur=True
    scene.render.motion_blur_shutter=.5
    scene.frame_end=limit
    scene.render.fps=30


def edit_bone(arm,name,angle):
    bone = arm.pose.bones[name]
    path = bone.path_from_id('rotation_quaternion')
    group = arm.animation_data.action.layers[0].strips[0].channelbag(arm.animation_data.action_slot)
    channels = [group.fcurves.find(path,index=i) for i in range(4)]
    if not all(channels):
        return
    local = bone.bone.matrix_local.to_quaternion().inverted()
    for points in zip(*(c.keyframe_points for c in channels),strict=True):
        f = points[0].co.x
        pitch,twist = angle(f)
        q = Quaternion(local @ Vector((0,1,0)),math.radians(pitch)) @ Quaternion(local @ Vector((0,0,1)),math.radians(twist))
        result = q @ Quaternion(tuple(k.co.y for k in points))
        for k,value in zip(points,result):
            k.co.y=value
    for fc in channels:
        fc.update()


def gait(scene):
    import column
    column.END=scene.frame_end+3
    column.bake(scene)
    for j,letter in enumerate('ABC',1):
        runner = scene.objects['Hunter '+letter]
        arm = scene.objects[f'Armature.{j:03}']
        phase_start, period = arm['run_clock']
        def phase(f):
            return (stride.motion_clock(arm,f)-phase_start)*math.tau/period
        for name,pitch,twist,delay in [('Waist',(-8.1,-10.,4.)[j-1],(5.,9.,6.)[j-1],.16),
                                       ('Spine02',(1.,-2.,4.)[j-1],(6.,8.,5.)[j-1],.44),
                                       ('Head',(-7,-3,-9)[j-1],-3,.8),
                                       ('L_Clavicle',1,3,.28),('R_Clavicle',-1,-3,.28)]:
            def move(f):
                a = phase(f)-delay
                turn={'Waist':-14.,'Spine02':-18.,'Head':30.}.get(name,0.) if j==1 else 0.
                return pitch+(1.5,1.1,2.1)[j-1]*math.sin(2*a),turn+twist*math.sin(a)
            edit_bone(arm,name,move)
        # 旧版は空中でも足底を地表に固定していた。左右の支持脚の切替で浮き上がる。
        for f in range(544,COUNT+3):
            t=phase(f)
            flight=max(0., (abs(math.sin(t+.12))-.74)/.26)
            side=(0.,.26+.29*(1-curve(f,640,35)),-.21)[j-1]
            close=0 if j!=3 else -.87+1.53*curve(f,613,122)
            key(runner,f,delta_location=(side+.2*close,-.11*side+.98*close,.009+.058*flight**1.4))
    stride.plant(scene)
    stride.level(scene)


def meadow(sc):
    # 実メッシュの群落を地形に沿わせる。手前は葉の中肋と先端を分け、奥は2節。
    from v4.s02_terrain import stage, height
    rng = np.random.default_rng(206508)
    grass = [bpy.data.materials['Grass • '+s] for s in ('copper stems','dry butter-gold','greener new shoots','shaded olive and straw')]
    for k,(near,far,width,count,steps) in enumerate([(-.48,.8,1.55,1600,6),(.8,3.8,3.6,4200,5),(3.8,11,9,7000,3),(11,24,18,5300,2)]):
        xy = rng.uniform((-width,near),(width,far),(count,2))
        xy[:,0]+=xy[:,1]*.15
        xy = xy[np.abs(xy[:,0]-.15*xy[:,1])<1.65+np.maximum(0,xy[:,1])*1.13]
        c,s = math.cos(.706858),math.sin(.706858)
        roots = np.array([stage(x*c-y*s,x*s+y*c,height(x*c-y*s,x*s+y*c)-.014) for x,y in xy])
        n = len(roots)
        growth = (.85+.17*np.sin(xy[:,0]*3.5+xy[:,1])+.12*np.cos(xy[:,1]*6.5))
        growth *= np.clip((xy[:,1]+.54)*2,.33,1)
        nleaf = (12,10,7,5)[k]
        z = np.repeat(rng.uniform(.24,.54,n)*growth,nleaf)
        z *= rng.uniform(.49,1.12,len(z))
        root = np.repeat(roots,nleaf,axis=0)
        a = rng.uniform(0,math.tau,len(z))
        root[:,:2] += rng.normal(0,.027,(len(z),2))
        bend = rng.uniform(.07,.68,len(z))
        radius = rng.uniform(.002,.0065,len(z))*(1+.4*k)
        t = np.linspace(0,1,steps+1)[None,:]
        dx = z[:,None]*bend[:,None]*t**1.54
        center = np.stack((dx*np.cos(a[:,None])+.091*z[:,None]*t*t,
                           dx*np.sin(a[:,None]),z[:,None]*t*(1-.31*bend[:,None]*t)),axis=2)
        center += root[:,None,:]
        w = radius[:,None]*(1.01-t**1.68)
        side = np.stack((-np.sin(a[:,None])*w,np.cos(a[:,None])*w,w*.16),axis=2)
        pos = np.stack((center-side,center+side),axis=2).reshape(-1,3).astype('f')
        base = np.arange(len(pos)).reshape(-1,steps+1,2)[:,:-1,0].ravel()
        faces = np.stack((base,base+1,base+3,base+2),axis=1).astype('i')
        mesh = bpy.data.meshes.new(f'Steppe {k}')
        mesh.vertices.add(len(pos))
        mesh.vertices.foreach_set('co',pos.ravel())
        mesh.loops.add(faces.size)
        mesh.loops.foreach_set('vertex_index',faces.ravel())
        mesh.polygons.add(len(faces))
        mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,4,dtype='i'))
        for m in grass:
            mesh.materials.append(m)
        colors = rng.choice(4,len(z),p=[.15,.34,.17,.34])
        mesh.polygons.foreach_set('material_index',np.repeat(colors,steps).astype('i'))
        mesh.update()
        obj=bpy.data.objects.new(mesh.name,mesh)
        sc.collection.objects.link(obj)
        obj.visible_shadow=k<3
        obj.shape_key_add(name='Roots')
        for j,phase in enumerate([0,math.pi/2]):
            gust = obj.shape_key_add(name=f'Wind {j}')
            points=pos.copy()
            move = np.sin(root[:,0]*1.8+root[:,1]*.86+phase)[:,None]*t*t*z[:,None]
            points[:,0] += np.repeat(.12*move.ravel(),2)
            points[:,1] += np.repeat(.035*move.ravel(),2)
            gust.data.foreach_set('co',points.ravel())
            gust.slider_min=-1
            for f in range(300,COUNT+6,4):
                key(gust,f,value=.7*math.sin(f*.104+phase)+.24*math.cos(f*.23-phase))
        if k==0:
            strike=obj.shape_key_add(name='Pressure from descending forefoot')
            points=pos.copy()
            along=.66*(root[:,0]-.528)+.751*(root[:,1]-.465)
            across=.751*(root[:,0]-.528)-.66*(root[:,1]-.465)
            fall=np.clip(2.43-((along+.21)/.56)**2-(across/.409)**2,0,1)
            displacement=(points[:,2]-np.repeat(root[:,2],(steps+1)*2))*np.repeat(fall,(steps+1)*2)
            swing=displacement*np.repeat(np.tanh(across*10),(steps+1)*2)
            points[:,2]-=.80*displacement
            points[:,0]+=.62*swing
            points[:,1]-=.57*swing+.31*displacement
            strike.data.foreach_set('co',points.ravel())
            for f,w in [(555,0.),(560,.43),(563,1.),(576,.94),(602,.63)]:
                key(strike,f,value=w)
            # zの一律縮小で茎が根ごと起伏の下に埋まらないよう、各株を根元から倒す。
            base_height=np.repeat(root[:,2],(steps+1)*2)
            canopy=pos.copy()
            canopy[:,2]-=.54*(pos[:,2]-base_height)*(1-np.repeat(fall,(steps+1)*2))
            trim=obj.shape_key_add(name='Backwash')
            trim.data.foreach_set('co',canopy.ravel())
            for f,w in [(525,0.),(558,.81),(578,.93),(602,.59)]:
                key(trim,f,value=w)
        growth=[(296,.001),(331,1.)]
        if k:
            growth.extend([(523,1.),(564,.42),(607,.31)])
        for f,v in growth:
            obj.scale.z=v
            obj.location.z=-24*(1-v)
            obj.keyframe_insert('scale',frame=f)
            obj.keyframe_insert('location',frame=f)


def pelt(sc):
    fur = sc.objects['Mammoth • weighted guard hairs']
    animal = fur.parent
    look.weather(animal.active_material)
    import leather
    leather.treatment(animal)
    nt = animal.active_material.node_tree
    bs = next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    xyz = nt.nodes.new('ShaderNodeTexCoord').outputs['Generated']
    noise=nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=46
    noise.inputs['Detail'].default_value=6
    nt.links.new(xyz,noise.inputs[0])
    split=nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(xyz,split.inputs[0])
    def mathnode(op,x,y):
        m=nt.nodes.new('ShaderNodeMath')
        m.operation=op
        for s,v in zip(m.inputs,[x,y]):
            if isinstance(v,(float,int)):
                s.default_value=v
            else:
                nt.links.new(v,s)
        return m.outputs[0]
    wet=mathnode('MULTIPLY',mathnode('SUBTRACT',1.,mathnode('MULTIPLY',split.outputs[2],4.8)),mathnode('MULTIPLY',3.,mathnode('SUBTRACT',noise.outputs[0],.24)))
    wet.node.use_clamp=True
    for socket,tint in [('Base Color',(.064,.025,.011,1)),('Roughness',(.34,.34,.34,1))]:
        m=nt.nodes.new('ShaderNodeMixRGB')
        nt.links.new(wet,m.inputs[0])
        nt.links.new(bs.inputs[socket].links[0].from_socket,m.inputs[1])
        m.inputs[2].default_value=tint
        nt.links.new(m.outputs[0],bs.inputs[socket])
    bump=nt.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=.004
    bump.inputs['Strength'].default_value=.53
    nt.links.new(noise.outputs[0],bump.inputs['Height'])
    nt.links.new(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    nt.links.new(bump.outputs[0],bs.inputs['Normal'])
    leather.toes(animal)
    hair=fur.active_material.node_tree
    for node in hair.nodes:
        if node.type=='BSDF_PRINCIPLED':
            node.inputs['Roughness'].default_value=.62
            node.inputs['Specular IOR Level'].default_value=.17
        if node.type=='BSDF_TRANSLUCENT':
            s=node.inputs[0]
            if s.is_linked:
                shade=hair.nodes.new('ShaderNodeMixRGB')
                shade.blend_type='MULTIPLY'
                shade.inputs[0].default_value=1.
                shade.inputs[2].default_value=(.48,.49,.52,1)
                hair.links.new(s.links[0].from_socket,shade.inputs[1])
                hair.links.new(shade.outputs[0],s)
    n=len(fur.data.vertices)
    pts=np.empty((n//10,5,2,3),'f')
    fur.data.vertices.foreach_get('co',pts.ravel())
    rng=np.random.default_rng(5727)
    # 既存のガードヘアを同じ皮膚ウェイトで短い下毛に分け、根元を散らす。
    under=fur.copy()
    under.data=fur.data.copy()
    under.name='Wool undercoat'
    for col in fur.users_collection:
        col.objects.link(under)
    roots=pts[:,0:1].mean(axis=2,keepdims=True)
    t=np.linspace(0,1,5)[None,:,None,None]
    drift=rng.normal(0,.00065,roots.shape)
    length=rng.uniform(.28,.64,roots.shape[:1]+(1,1,1))
    for block in under.data.shape_keys.key_blocks:
        q=np.empty_like(pts)
        block.data.foreach_get('co',q.ravel())
        p=q[:,0:1].mean(axis=2,keepdims=True)
        mid=q.mean(axis=2,keepdims=True)
        q[:]=p+(mid-p)*length+drift*(1+t)+(q-mid)*1.75
        block.data.foreach_set('co',q.ravel())
    under.visible_shadow=False
    # 胸から腰にかけて、根元の動きを継承した長毛の先だけに慣性を加える。
    import column
    from column_math import LAG_UNIT
    for name,u in (('Chest lag',1),('Pelvis lag',0)):
        block=fur.shape_key_add(name=name,from_mix=False)
        weight=np.clip((roots[:,:,:,2:]-.26)/.16,0,1)
        chest=np.clip((roots[:,:,:,0:1]+.20)/.27,0,1)
        weight*=chest if u else (1-chest)
        coords=pts.copy()
        coords[:,:,:,2:]+=t**1.75*weight*LAG_UNIT
        coords[:,:,:,0:1]+=t**2*weight*.007
        block.data.foreach_set('co',coords.ravel())
        block.slider_min=-1
        for f in range(420,sc.frame_end+5):
            # 既に伝わる体幹変位を引き、3フレーム前の圧縮と反発を伝える。
            key(block,f,value=column.inertia(f,u)/(LAG_UNIT*animal.matrix_world.to_scale().z))
    # 減衰ばねを四肢ごとに駆動。風と脚の実測角加速度に応じる。
    arm=sc.objects['Armature']
    group=arm.animation_data.action.layers[0].strips[0].channelbag(arm.animation_data.action_slot)
    for j,(leg,side) in enumerate([(0,'Left'),(0,'Right'),(1,'Left'),(1,'Right')]):
        bone=arm.pose.bones[f'tripo::{leg}_{side}_Limb_0']
        channels=[group.fcurves.find(bone.path_from_id('rotation_quaternion'),index=k) for k in range(4)]
        if not all(channels):
            raise ValueError(bone.name)
        rot=np.array([Quaternion(tuple(c.evaluate(f) for c in channels)).to_exponential_map()[:] for f in range(420,sc.frame_end+5)])
        swing=rot[:,np.argmax(np.ptp(rot,axis=0))]
        acceleration=np.gradient(np.gradient(swing))*900
        center=np.array(bone.bone.head_local)
        mask=(roots[:,0,0,0]*np.sign(center[0])>0)&(roots[:,0,0,1]*np.sign(center[1])>0)
        weight=np.clip((.45-roots[:,:,:,2:])/.26,0,1)*mask[:,None,None,None]
        block=fur.shape_key_add(name=f'Inertial response {j}',from_mix=False)
        coords=pts.copy()
        coords[:,:,:,0:1]+=t**2*weight*.014
        coords[:,:,:,1:2]+=t**2*weight*.003
        block.data.foreach_set('co',coords.ravel())
        block.slider_min=-1.
        x=v=0
        for f,a in enumerate(acceleration,420):
            for _ in range(4):
                v+=(-134*x-12*v-1.4*a+13*math.sin(f*.21+j))/120
                x+=v/120
            key(block,f,value=math.tanh(x))


def optimize(sc):
    cy=sc.cycles
    # 材質の逆光補正を、数百万個の面光源としてサンプリングさせない。
    for mat in bpy.data.materials:
        if not mat.name.startswith(('MARS_', 'Mars corona', 'title_')):
            mat.cycles.emission_sampling='NONE'
    cy.volume_bounces=0
    cy.volume_step_rate=6.5
    cy.volume_max_steps=64
    cy.max_bounces=3
    cy.diffuse_bounces=1
    cy.glossy_bounces=1
    cy.transparent_max_bounces=5
    cy.texture_limit_render='4096'
    for o in sc.objects:
        if o.name.startswith('Crushed grass'):
            # 元の穂の形状を保ち、折れる前の茎だけ伸ばす。
            if int(o.name.split()[-1])<=42:
                for name in ('Upright','Breeze in the grass'):
                    shape=o.data.shape_keys.key_blocks[name]
                    points=np.empty((len(shape.data),3),'f')
                    shape.data.foreach_get('co',points.ravel())
                    h=points[:,2]-points[:,2].min()
                    points[:,2]+=.14*np.minimum(h,h.max()*.68)
                    shape.data.foreach_set('co',points.ravel())
            for fc in curves(o.data.shape_keys.animation_data.action):
                if 'Folded by the hoof' in fc.data_path:
                    for p in fc.keyframe_points:
                        if 434<p.co.x<460:
                            p.co.x-=1.76
                            p.handle_left.x-=1.76
                            p.handle_right.x-=1.76
                            if p.co.y>=.85:
                                p.co.y=1.
                    fc.update()
        if o.type=='VOLUME':
            if not o.data.packed_file or not o.data.grids.load():
                raise RuntimeError(o.name)
            if o.name.startswith('Contact plume'):
                o.visible_shadow=False
                o.delta_scale=(.9,.9,.79)
        if o.name.startswith('Contact plume') and o.type=='MESH' and 'initial' not in o.name:
            o.animation_data_clear()
            o.hide_render=o.hide_viewport=True
    for i in range(1,4):
        a=sc.objects[f'Armature.{i:03}']
        start,end=a.animation_data.action.frame_range
        a['run_clock']=(start,end-start)


def hoof_light(sc):
    from v4.s02_terrain import direction
    # 着地直前に前脚が旧面光源を横切る。受光面から光源までの距離を確保し、
    # 面積を広げて地面からの返りを作る。影と毛の陰影は維持する。
    # 旧版は蹄の軌道上に地面の面光源があり、脚の半分だけ照らしていた。
    soil=sc.objects['Under the mammoth • reflected straw and soil']
    soil.animation_data_clear()
    soil.constraints.clear()
    soil.rotation_mode='QUATERNION'
    soil.location=(-.54,-1.3,-25.46)
    soil.rotation_quaternion=Vector((0,0,1)).to_track_quat('-Z','Y')
    soil.data.size=5.3
    for ch in curves(soil.data.animation_data.action):
        if ch.data_path=='energy':
            for p in ch.keyframe_points:
                p.co.y*=.51
                p.handle_left.y*=.51
                p.handle_right.y*=.51
            ch.update()
    follow=sc.objects['Pursuit • meadow bounce under the belly']
    follow.location+=direction(1.5,-1.2,.25)
    follow.data.size=4.4
    lamp=sc.objects['Hoof • pale light rebounding off the patch']
    source=lamp.matrix_world.copy()
    aim=source.translation+direction(-.2,.76,-.17)
    lamp.location=Vector((.88,-1.59,-22.94))
    lamp.rotation_mode='QUATERNION'
    lamp.rotation_quaternion=(aim-lamp.location).to_track_quat('-Z','Y')
    lamp.data.size=1.68
    channel=next(fc for fc in curves(lamp.data.animation_data.action) if fc.data_path=='energy')
    for p in channel.keyframe_points:
        x=p.co.x
        gain=4.9+5.4*curve(x,557,10)
        p.co.y*=gain
        p.handle_left.y*=gain
        p.handle_right.y*=gain
    channel.update()
    bpy.context.view_layer.update()
    print('HOOF_LIGHT',dict(old=[list(r) for r in source],new=[list(r) for r in lamp.matrix_world],
        keys=[tuple(p.co) for p in channel.keyframe_points]),flush=True)


def impact_origins(sc):
    # パック内の砂利とVDBを作業コピー上で再配置。旧発生点は28個の土粒の初期座標から求める。
    from collections import defaultdict
    import column
    import huntqa
    piles=defaultdict(list)
    init=defaultdict(list)
    for o in sc.objects:
        token=o.name.split()[-1].split('.')
        if not (o.name.startswith('Earth clast ') or
                (o.name.startswith('Contact plume ') and o.type=='VOLUME')):
            continue
        if len(token)!=3 or not all(t.isdigit() for t in token):
            continue
        index,stamp,slot=map(int,token)
        if index!=0:
            # 狩人の旧軌跡とその残像を消し、後段の新しい接地で生成し直す。
            o.animation_data_clear()
            o.hide_render=o.hide_viewport=True
            continue
        if stamp<=452:
            continue
        piles[stamp].append(o)
        if o.type=='MESH':
            coords={fc.array_index:fc.keyframe_points[0].co.y
                    for fc in curves(o.animation_data.action) if fc.data_path=='location'}
            if len(coords)==3:
                init[stamp].append([coords[i] for i in range(3)])
    arm=sc.objects['Armature']
    for k,stamp in enumerate(sorted(piles)):
        i=k%4
        source=column.frame_at(column.FIRST_STRIKE+(k+1)*column.STRIDE*.25)
        sc.frame_set(int(source)+1,subframe=source%1)
        target=arm.matrix_world@arm.pose.bones[column.NAMES[i]+'3'].head
        target.z-=huntqa.ground(target)
        before=Vector(np.mean(init[stamp],axis=0))
        before.z-=huntqa.ground(before)
        dt=source-frame(stamp)
        if abs(dt)>2.1:
            raise RuntimeError(('蹴り土と接地順の矛盾',stamp,source,dt))
        for o in piles[stamp]:
            o.delta_location+=target-before
            for fc in curves(o.animation_data.action):
                for pt in fc.keyframe_points:
                    pt.co.x+=dt
                    pt.handle_left.x+=dt
                    pt.handle_right.x+=dt
                fc.update()
        print('FOOTFALL',i,stamp,source,list(target),list(target-before),flush=True)


def dust(sc):
    from v4.s02_skies import place_volume,render_window
    import huntqa
    # 後脚の手前で積み重なる旧ウェイクは、蹴り上げた地面から離れる間に散らす。
    for volume in bpy.data.volumes:
        if not volume.name.startswith('Dust •'):
            continue
        nt=volume.materials[0].node_tree
        fog=next(n for n in nt.nodes if n.type=='PRINCIPLED_VOLUME')
        clear=nt.nodes.new('ShaderNodeValue').outputs[0]
        for f,amount in [(560,.28),(567,.31),(579,.58),(592,1.),(604,.61),(616,.18),(625,.105),(633,.26),(644,.72),(654,1.)]:
            key(clear,f,default_value=amount)
        for name in ('Density','Emission Strength'):
            target=fog.inputs[name]
            multiply=nt.nodes.new('ShaderNodeMath')
            multiply.operation='MULTIPLY'
            nt.links.new(target.links[0].from_socket,multiply.inputs[0])
            nt.links.new(clear,multiply.inputs[1])
            nt.links.new(multiply.outputs[0],target)
    # 旧版の狩人の接地点は時間を詰めた動作と異なる。新しい支持脚から蹴り土を発生。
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
    impact_origins(sc)
    strikes=[]
    for j in range(1,4):
        arm=sc.objects[f'Armature.{j:03}']
        for frame in arm['plant_contacts']:
            if not 631<=frame<=sc.frame_end+3:
                continue
            sc.frame_set(int(frame),subframe=frame%1.)
            toe=min((stride.marker(arm,s) for s in stride.SIDES),key=lambda p:p.z)
            toe.z-=huntqa.ground(toe)
            before=arm.matrix_world@arm.pose.bones['Pelvis'].head
            sc.frame_set(int(frame)+2,subframe=frame%1.)
            heading=(arm.matrix_world@arm.pose.bones['Pelvis'].head)-before
            heading.z=0.
            strikes.append((j,frame,toe,heading.normalized()))
    if sc.get('continue_to'):
        import column
        arm=sc.objects['Armature']
        # 前カットの最後の右後肢から、次の右前肢、その先へ。
        for k in range(3,190):
            step=column.frame_at(column.FIRST_STRIKE+(k+1)*column.STRIDE*.25)
            if step<=COUNT+.25:
                continue
            if step>sc.frame_end:
                break
            sc.frame_set(int(step)+1,subframe=step%1.)
            point=arm.matrix_world@arm.pose.bones[column.NAMES[k%4]+'3'].head
            point.z-=huntqa.ground(point)
            strikes.append((0,step,point,Vector((.15,1.,0.)).normalized()))
    for obj in stored:
        obj.hide_viewport=False
    receivers=bpy.data.collections.get('Footfalls • raking light receivers')
    clod=sc.objects['Earth clast 0.452.0']
    # 直前カットで既に発生した土粒が乱数列の変更で移動しないよう、延長分は末尾に置く。
    for j,f,point,heading in sorted(strikes,key=lambda s:s[1]>COUNT+3):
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
        for i in range(11):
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


def link_meadow():
    """配置側と複製元で受光対象を統一する。元のライトと株の位置は変えない。"""
    groups=[bpy.data.collections[n] for n in (
        'Seed heads • side light receivers','Valley floor • early sun receivers')]
    matched=set()
    for obj in bpy.data.objects:
        if obj.type!='MESH' or 'field layer' not in obj.name or 'tuft_size' not in obj.data.attributes:
            continue
        nodes=[node for m in obj.modifiers if m.type=='NODES' for node in m.node_group.nodes
               if node.bl_idname=='GeometryNodeObjectInfo' and node.inputs['As Instance'].default_value]
        source,=[n.inputs['Object'].default_value for n in nodes]
        if 'template L' not in source.name or any(obj.name not in g.objects for g in groups):
            raise RuntimeError('草の複製設定が原板と異なる '+obj.name)
        # 遠景でも株単位でLODを選別済み。描く穂は実体、複製元とも影を落とす。
        obj.visible_shadow=source.visible_shadow=True
        for g in groups:
            if source.name not in g.objects:
                g.objects.link(source)
        matched.add(source.name)
    if len(matched)!=30:
        raise RuntimeError('草の複製元を確認 '+str(len(matched)))
    bpy.context.view_layer.update()
    print('FIELD_RECEIVERS',len(matched),flush=True)


def build(sc):
    optimize(sc)
    link_meadow()
    retime(sc)
    hoof_light(sc)
    import fields
    fields.scene_time([(f,clock(f)) for f in (1,280,440,*range(550,632,2),724)])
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
    lens_path(sc)
    meadow(sc)
    gait(sc)
    import grip
    grip.fit(sc,692)
    pelt(sc)
    import groom
    fur=sc.objects['Mammoth • weighted guard hairs']
    if NEED_COAT:
        groom.ankle_coat(sc,fur.parent,fur)
        dust(sc)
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
    return sc.objects['Woolly Mammoth']


def cull(sc,f):
    for index in range(4):
        a=sc.objects[f'Steppe {index}']
        a.hide_render=a.hide_viewport=f<292
    for n in ('Wool undercoat','Ankle wool','Mammoth • weighted guard hairs'):
        a=sc.objects.get(n)
        if a:
            a.hide_render=a.hide_viewport=f<490 or (n=='Ankle wool' and f>660)
    for o in sc.objects:
        if o.name.startswith(('Footstep ','Earth clast ','Acacia ','Cloud ','Basin cloud ','Contact plume','Crushed grass')):
            if o.hide_render:
                continue
            m=sc.camera.matrix_world.inverted()@o.matrix_world
            pts=[m@Vector(p) for p in o.bound_box]
            span=24/sc.camera.data.lens
            if all(p.z>.1 for p in pts) or any(all(k*p[i]>-p.z*span+1.2 for p in pts) for k in (-1,1) for i in (0,1)):
                o.hide_render=True


def lens_path(sc):
    # 走路の先で鼻の曲線に接していた中景の一本を林の外縁へ移す。
    tree=sc.objects['Acacia 1.205']
    import huntqa
    mat=tree.matrix_world.copy()
    level=huntqa.ground(mat.translation)
    mat.translation+=Vector((0.,13.,0.))
    mat.translation.z+=level-huntqa.ground(mat.translation)
    tree.matrix_world=mat
    # s433〜515はパック原板のレール、20.3mmの寄りと手振れ、股下への下降を維持。
    # 草原への降下後、追加の葉が前玉をかすめる分のみ後退する。
    for f in range(300,548,2):
        approach=curve(f,310,64)*(1-curve(f,400,125))
        key(sc.camera,f,delta_location=(.017*approach,-.058*approach,.008*approach))

    # 後ろ脚の真下を抜けてから横移動を始める。肩上の槍から最後尾の石突までを画面内に保つ。
    def sweep(f):
        start=curve(f,644,15)
        return start*(1-curve(f,659,19)),start*(1-curve(f,658,12))
    for f in range(638,707):
        u=curve(f,641,24)*(1-curve(f,667,32))
        x,y=sweep(f)
        key(sc.camera,f,delta_location=(-.94*u-1.36*x,-1.12*u-1.63*y,0.))
    cam=sc.camera
    group=cam.animation_data.action.layers[0].strips[0].channelbag(cam.animation_data.action_slot)
    channels=[group.fcurves.find('rotation_quaternion',index=i) for i in range(4)]
    def release(f):
        return curve(f,647,18)*(1-curve(f,667,18)),curve(f,654,23)*(1-curve(f,677,25))
    def threat(f):
        # 股下を抜けた後だけ、巻き上がる鼻の前に余白を取る。
        return curve(f,661,14)*(1-curve(f,682,21))
    for keys in zip(*(ch.keyframe_points for ch in channels),strict=True):
        f=keys[0].co.x
        if 644<f<703:
            a,b=release(f)
            q=Quaternion((0,0,1),-.054*a-.016*b+.054*threat(f)-.052*sweep(f)[1])@Quaternion(tuple(k.co.y for k in keys))
            for point,v in zip(keys,q):
                point.co.y=v
    for fc in channels:
        fc.update()
    for fc in curves(cam.data.animation_data.action):
        if fc.data_path not in ('lens','dof.focus_distance'):
            continue
        for point in fc.keyframe_points:
            f=point.co.x
            a,b=release(f)
            if fc.data_path=='lens':
                point.co.y*=1-.104*a-.039*b-.052*threat(f)-.046*sweep(f)[1]
            else:
                point.co.y+=.91*curve(f,641,24)*(1-curve(f,667,32))
        fc.update()
