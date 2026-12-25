"""Scene05。発射場の実寸座標を引き継ぎ、組立から白煙までを一台で撮る。"""
from pathlib import Path
from math import sin,cos,pi,radians,atan2
import json,sys,random
import bpy,bmesh
import numpy as np
from mathutils import Vector,Quaternion,Matrix
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import v2_asset_loader as loader
from v4.s02_skies import set_keys as keys, vector_node
from v4.s02_terrain import math_node
D=ROOT/'assets/v2_gallery_models/_pipeline_runs/scene05'
guide=json.loads((D/'design_plan.json').read_text())['camera']['guide']
prior=json.loads((D.parent/'scene04/end_state.json').read_text())
s=bpy.context.scene
cam=s.camera
objects=s.objects
hero=objects['S04_SaturnV_Hero']
stage=[objects[f'Saturn stage {i}'] for i in (1,2,3)]
hardware=objects['Pad hardware']
rng=random.Random(501)
centres=((0.,0.),(5.135,0.),(-5.135,0.),(0.,5.135),(0.,-5.135))


def inherit():
    s.frame_set(432)
    pad=objects['Launchpad_Root']
    keep={pad,cam,*pad.children_recursive}
    keep.discard(objects['Saturn drafting ribs'])
    for o in list(objects):
        if o not in keep and not o.name.startswith('Pad_Sun_'):
            bpy.data.objects.remove(o,do_unlink=True)
        else:
            o.animation_data_clear()
            if o.data: o.data.animation_data_clear()
    s.animation_data_clear()
    for owner in [s.world,*bpy.data.materials,*bpy.data.lights]:
        owner.animation_data_clear()
        if owner.node_tree: owner.node_tree.animation_data_clear()
    s.timeline_markers.clear()
    s.frame_start,s.frame_end=1,288
    s.render.use_persistent_data=False
    s.cycles.volume_step_rate=.35
    s.cycles.volume_bounces=8
    s.cycles.volume_max_steps=2048
    s.cycles.max_bounces=10
    bpy.data.orphans_purge(do_recursive=True)
    s.frame_set(1)
    for f,label in [(1,'19 Assembly'),(69,'Radio cue'),(73,'20 Countdown 5'),(97,'4 Vent'),
                    (121,'3 Floodlights'),(145,'2 Deluge'),(169,'1 Release'),(193,'21 Ignition 0'),
                    (199,'Liftoff'),(241,'22 Underflight'),(287,'Silence')]:
        s.timeline_markers.new(label,frame=f)


def smooth(a,b,f):
    t=min(1.,max(0.,(f-a)/(b-a)))
    return t**3*(10+t*(-15+6*t))


def lift(f):
    t=max(0.,(f-199)/24)
    return t*t*(3.7+.44*t)


def trajectory():
    # 区分Hermite。単調な区間に限って前後の傾きの調和平均を取る。
    for j,d,a,l in [(4,107,20,28),(5,59,21,27),(6,45,26,26),(7,34,50,24),(8,23,128,21)]:
        guide[j][1],guide[j][2],guide[j][4]=d,a,l
    points=np.array(guide+[[264,10.6,224,25.85,30,71,0,0],[276,0,224,26,36,90,0,0],
                           [288,0,224,26,36,90,0,0]],float)
    points[-4,0]=240
    points[-5:,5]=[9.,9.+0.,85,90,90]
    x=points[:,0]
    y=points[:,1:]
    slope=np.diff(y,axis=0)/np.diff(x)[:,None]
    v=np.zeros_like(y)
    v[0]=np.array([77.29,1.59,-36.6422,0,0,.216189,0])/24
    for j,(a,b) in enumerate(zip(slope,slope[1:]),1):
        v[j]=np.divide(2*a*b,a+b,where=a*b>0,out=np.zeros_like(a))
    for f in range(2,289):
        i=np.searchsorted(x,f)-1
        h=x[i+1]-x[i]
        t=(f-x[i])/h
        d,az,z,lens,tilt,sy,roll=(y[i]*(1+2*t)+h*v[i]*t)*(1-t)**2+(y[i+1]*(3-2*t)-h*v[i+1]*(1-t))*t*t
        if f>=193:
            target=atan2(2.25+lift(f-2.5),19.8)*180/pi
            target+=max(0.,9.-atan2(2.25,19.8)*180/pi)*(1-smooth(201,224,f))
            # 上向き投影で塔を左上に残す。x正側の顎より先にカメラを高くする。
            high=smooth(240,259,f)
            z=21.45+4.55*high
            angle=atan2(20+lift(f)-z-1.55,d)*180/pi
            tilt=target+(angle-target)*smooth(240,261,f)
        a=radians(az)
        q=Quaternion((0,0,1),-a)@Quaternion((1,0,0),pi/2+radians(tilt))@Quaternion((0,0,1),radians(roll))
        yield f,(800-d*sin(a),-d*cos(a),z),q,lens,sy


def motion():
    poses=[(f,row['camera_position'],Quaternion(row['camera_quaternion_wxyz']),row['lens_mm'],row['shift'][1])
           for f,row in enumerate((prior['previous'],prior))]
    last=poses[0][2]
    arms=[objects[f'Swing arm {z}.0'] for z in (88,63,36)]
    for f,loc,q,lens,sy in poses+list(trajectory()):
        q.make_compatible(last)
        last=q
        for o,key,value in ((cam,'location',loc),(cam,'rotation_quaternion',q),(cam.data,'lens',lens),
                            (cam.data,'shift_y',sy),(hero,'location',(800,0,20+lift(f)))):
            keys(o,key,[(f,value)])
        gap=4+.577/24*(2-.125*(min(5,f)-5)**2 if f>0 else -1.)
        lo=gap*(1-smooth(24,57,f))
        hi=gap*(1-smooth(33,69,f))
        for obj,height in zip(stage[1:],(lo,lo+hi)):
            keys(obj,'location',[(f,(0,0,height))])
        for i,arm in enumerate(arms):
            a=-.86-.06634/24*(3-(min(7,f)-7)**2/12)
            joined=smooth(10,43,f)
            release=smooth(73+i*24,113+i*24,f)
            a+=(-.07-a)*joined-1.18*release
            keys(arm,'rotation_euler',[(f,(0,0,a))])
            if i==0:
                keys(arm,'location',[(f,(19.78,-1,88+(lo+hi-6.3)*smooth(9,37,f)*(1-smooth(37,65,f))))])
            part=arm.children[0]
            reach=(6.06,3.94,4.0)[i]*joined
            keys(part,'location',[(f,(-4.4-reach,0,0))])
    crane=objects['p1_07_hammerhead_crane']
    keys(crane,'rotation_euler',[(1,(0,0,pi/2)),(90,(0,0,2.55)),(175,(0,0,3.05))])
    objects['Cylinder.001'].location.z=47.13
    for i in range(4):
        parent=objects[f'Pad_Clamp_{i}']
        jaw=objects[f'Pad_Clamp_{i}1']
        pivot=empty('Clamp hinge',parent,(0,0,3.65))
        jaw.parent=pivot
        jaw.location.z-=3.65
        keys(pivot,'rotation_euler',[(171+i,(0,0,0)),(194+i,(0,0,-2.55))])


def empty(name,parent,loc):
    o=bpy.data.objects.new(name,None)
    s.collection.objects.link(o)
    o.parent=parent
    o.location=loc
    return o


def mesh(name,parent,loc,mat,verts,faces):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.update()
    o=bpy.data.objects.new(name,data)
    s.collection.objects.link(o)
    o.parent=parent
    o.location=loc
    data.materials.append(mat)
    return o


def sleeve(name,parent,pos,mat,profile):
    n=56
    verts=[(r*cos(i*2*pi/n),r*sin(i*2*pi/n),z) for r,z in profile for i in range(n)]
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(profile)-1) for i in range(n)]
    o=mesh(name,parent,pos,mat,verts,faces)
    for p in o.data.polygons: p.use_smooth=True
    return o


def hardware_detail():
    deck=objects['Pad_DeckTop']
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=7.76,depth=7,location=(800,0,18))
    cutter=bpy.context.object
    modifier=deck.modifiers.new('Flame trench','BOOLEAN')
    modifier.object=cutter
    modifier.operation='DIFFERENCE'
    bpy.context.view_layer.objects.active=deck
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    ref=objects['Section 1 1'].data.materials
    metal,wall=ref[2],ref[3]
    # 初代の単層ベルだけを両半体から除き、同じ輪郭を二重壁に旋削する。
    for side in ['-1','1']:
        data=objects['Section 1 '+side].data
        bm=bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==3 and f.calc_center_median().z<4.61
                                  or f.material_index==2 and f.calc_center_median().z<2.],context='FACES')
        bm.to_mesh(data)
        bm.free()
    sleeve('Heat shield',stage[0],(0,0,4.22),wall,[(.001,0),(6.68,0),(6.68,.18)])
    sleeve('Trench rim',hardware,(0,0,0),metal,[(7.76,-.35),(7.76,.04),(8.02,.04),(8.02,0)])
    profile=[(2.46,0),(2.27,.7),(1.92,1.6),(1.47,2.7),(1.04,3.7),(1.24,4.6)]
    for i,(x,y) in enumerate(centres):
        bell=empty(f'F1 port {i}',stage[0],(x,y,0))
        sleeve('Inconel wall',bell,(0,0,0),wall,profile+[(r-.13,z) for r,z in reversed(profile)]+[profile[0]])
        for j,z in enumerate((0,.32,.61,.91,1.14,1.47,1.72,1.99,2.26,2.5,2.78,3,3.3,3.52,3.83)):
            r=float(np.interp(z,[b for a,b in profile],[a for a,b in profile]))
            t=.076 if j in (0,5,9,13) else .028
            sleeve('Bell rib',bell,(0,0,z),metal if t>.03 else wall,
                   [(r-.05,0),(r+t,0),(r+t*.6,t*1.8),(r-.10,t*1.9)])
    for i in range(4):
        bracket=objects[f'Pad_Clamp_{i}']
        sleeve('Hinge cap',bracket,(0,0,3.41),metal,[(.48,0),(.48,.93),(.35,.99),(.001,.99)])
        for side in [-1,1]:
            y=side*.89
            strut=sleeve('Hydraulic ram',bracket,(-1.25,y,.10),wall,
                         [(.29,0),(.29,.27),(.22,.27),(.22,1.81),(.27,1.81),(.27,2.02),(.14,2.02),(.14,3.42)])
            strut.rotation_euler.y=.37
            for z in (.34,1.72,2.12,3.21):
                sleeve('Piston collar',strut,(0,0,z),metal,[(.14,0),(.258,0),(.258,.11),(.14,.11)])
            for z in (.55,1.1,1.65,2.2,2.75,3.3):
                rivet=sleeve('Clamp bolt',bracket,(.38,y*.96,z),metal,[(.11,0),(.11,.07),(.001,.07)])
                rivet.rotation_euler.x=-side*pi/2
    for i,arm in enumerate(objects[f'Swing arm {z}.0'] for z in (88,63,36)):
        for side in (-1,1):
            pipe=sleeve('Telescoping pipe',arm,(-.1,.64*side,1.),metal,[(.14,0),(.14,1.)])
            pipe.rotation_euler.y=-pi/2
            keys(pipe,'scale',[(1,(1,1,.01)),(15,(1,1,.01)),(51,(1,1,6.3 if i==0 else 4.3))])
    for side in (-1,1):
        for y in (-1,1):
            for j in range(3):
                loc=(side*(17+.69*(j-1)),y*13,0)
                sleeve('Searchlight stand',hardware,loc,metal,[(.28,0),(.16,.3),(.08,2.1),(.16,2.25)])
                lamp=sleeve('Reflector',hardware,(*loc[:2],2.35),wall,[(.01,-.25),(.28,-.12),(.29,.22)])
                lamp.rotation_mode='QUATERNION'
                lamp.rotation_quaternion=(Vector((0,0,10))-lamp.location).to_track_quat('Z','Y')
                lens=sleeve('Reflector glass',lamp,(0,0,.205),bpy.data.materials['Mat_S04_MastLamp'],[(.01,0),(.27,0)])
    for key,loc,size in [('14',(-15,6,0),3.7),('15',(-14,10,0),2.5),('22',(16,13,0),6.6)]:
        obj=loader.load_v2_asset('p1_'+key,ground=True,center_xy=True,target_size_m=size)
        obj.parent=hardware
        obj.location=loc
        obj.rotation_euler.z=.5*pi

from v4.s02_terrain import noise_texture,map_texture
from functools import partial


def volume(name,fire=False,density=1.6):
    # v4の軸距離・乱流の式をノズル原点を持つ単一の境界箱に統合。
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    new=tree.nodes.new
    link=tree.links.new
    M=partial(math_node,tree)
    V=partial(vector_node,tree)
    ramp=partial(map_texture,tree)
    out=new('ShaderNodeOutputMaterial')
    pv=new('ShaderNodeVolumePrincipled')
    link(pv.outputs[0],out.inputs['Volume'])
    pv.inputs['Color'].default_value=(.89,.87,.83,1.)
    pv.inputs['Anisotropy'].default_value=.26
    tc=new('ShaderNodeTexCoord').outputs['Generated']
    coord=V('MULTIPLY',tc,(1.,1.,1.75 if fire else 1.))
    if fire:
        keys(coord.node.inputs[1],'default_value',[(193,(1.35,1.35,.81)),(221,(1.35,1.35,.81)),(230,(1.,1.,1.75))])
    advect=new('ShaderNodeVectorMath')
    advect.operation='ADD'
    link(coord,advect.inputs[0])
    keys(advect.inputs[1],'default_value',[(1,(0,0,0)),(288,(.32,0,32 if fire else -.54))])
    p=advect.outputs[0]
    fbm=noise_texture(tree,p,5.3 if fire else 4.,5.,.63).outputs[0]
    cellular=new('ShaderNodeTexVoronoi')
    cellular.inputs['Scale'].default_value=6.
    link(p,cellular.inputs['Vector'])
    noise=M('ADD',M('MULTIPLY',M('SUBTRACT',.5,fbm),.87),M('MULTIPLY',M('SUBTRACT',cellular.outputs['Distance'],.52),.19))
    if not fire:
        r=V('DISTANCE',tc,(.5,.5,.5))
        surface=M('ADD',r,noise)
        mask=M('MULTIPLY',ramp(surface,.38,.21),ramp(r,.5,.394))
        link(M('MULTIPLY',mask,density),pv.inputs['Density'])
        return mat
    xy=V('MULTIPLY',tc,(1.,1.,0.))
    radius=V('DISTANCE',xy,(.5,.5,0))
    sep=new('ShaderNodeSeparateXYZ')
    link(tc,sep.inputs[0])
    dist=M('SUBTRACT',1.,sep.outputs['Z'])
    shock=M('SINE',M('MULTIPLY',dist,38.),0.)
    fall=M('SUBTRACT',1.,M('MULTIPLY',dist,.66))
    phase=M('MULTIPLY',M('ADD',shock,1.),.043)
    r=M('DIVIDE',M('ADD',radius,M('MULTIPLY',noise,M('ADD',.56,dist))),fall)
    hot=ramp(M('SUBTRACT',r,phase),.133,.046)
    outer=M('MULTIPLY',ramp(r,.37,.198),ramp(radius,.402,.3))
    mask=M('MULTIPLY',outer,ramp(dist,1.,.34))
    link(M('MULTIPLY',mask,.105),pv.inputs['Density'])
    color=new('ShaderNodeBlackbody')
    link(M('ADD',2190.,M('MULTIPLY',hot,2310.)),color.inputs['Temperature'])
    link(color.outputs[0],pv.inputs['Emission Color'])
    power=M('ADD',.63,M('MULTIPLY',hot,3.7))
    keys(power.node.inputs[0],'default_value',[(193,.33),(224,.33),(230,.63)])
    gain=power.node.inputs[1].links[0].from_node
    keys(gain.inputs[1],'default_value',[(193,1.84),(224,1.84),(230,3.7)])
    # ノズル出口は明るさのむらと流線を残す。
    keys(phase.node.inputs[1],'default_value',[(193,.029),(224,.029),(230,.043)])
    link(M('MULTIPLY',mask,power),pv.inputs['Emission Strength'])
    return mat


def box(name,parent,loc,mat,fire=False):
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=2.)
    if fire:
        for v in bm.verts: v.co.z=(v.co.z-1.)*.5
    data=bpy.data.meshes.new(name)
    bm.to_mesh(data)
    bm.free()
    obj=bpy.data.objects.new(name,data)
    s.collection.objects.link(obj)
    obj.parent=parent
    obj.location=loc
    data.materials.append(mat)
    obj.display_type='WIRE'
    return obj


def light(name,parent,pos,size,color,power,aim=None):
    data=bpy.data.lights.new(name,'SPOT' if aim else 'POINT')
    data.color=color
    data.shadow_soft_size=size
    obj=bpy.data.objects.new(name,data)
    s.collection.objects.link(obj)
    obj.parent=parent
    obj.location=pos
    if aim:
        obj.rotation_mode='QUATERNION'
        data.spot_size=radians(32)
        data.spot_blend=.65
        keys(obj,'rotation_quaternion',[(f,(Vector(target)-Vector(pos)).to_track_quat('-Z','Y')) for f,target in aim])
    keys(data,'energy',power)
    return obj


def spray(name,mat,parent,a,b,start,end,size):
    o=box(name,parent,start,mat)
    keys(o,'hide_render',[(0,True),(a,False),(b,True)])
    keys(o,'location',[(a,start),(b,end)])
    mid=a+int((b-a)*.25)
    keys(o,'scale',[(a,(.02,)*3),(mid,tuple(.75*x for x in size)),(b,size)])
    # 各境界箱の寿命末尾で希薄化する。急な非表示を避ける。
    if b<=288:
        copied=mat.copy()
        anim=copied.node_tree.animation_data
        if anim and anim.action: anim.action=anim.action.copy()
        o.data.materials[0]=copied
        pv=next(n for n in copied.node_tree.nodes if n.type=='PRINCIPLED_VOLUME')
        mult=pv.inputs['Density'].links[0].from_node
        keys(mult.inputs[1],'default_value',[(a,mult.inputs[1].default_value),
            (a+int(.54*(b-a)),mult.inputs[1].default_value),(b,0.)])
    return o


def sparks():
    mat=bpy.data.materials.new('Welding amber')
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Emission Color'].default_value=(1.,.27,.031,1.)
    bsdf.inputs['Emission Strength'].default_value=18
    for z,r,a,parent in [(47.,6.61,29,stage[0]),(82.8,4.52,33,stage[1])]:
        for side in (-1,1):
            loc=Vector((r*side,-1.,z))
            light('Arc',parent,loc,.32,(1.,.39,.14),[(a-1,0),(a+2,2300),(a+17,1800),(a+21,0)])
            for i in range(42):
                v=Vector((side*rng.uniform(1,7),rng.uniform(-4,2),rng.uniform(-2,5)))
                t=a+rng.randint(-3,17)
                duration=min(rng.randint(7,13),(57 if z<60 else 69)-t)
                o=box('Slag',parent,loc,mat)
                o.rotation_mode='QUATERNION'
                keys(o,'hide_render',[(0,True),(t,False),(t+duration,True)])
                for j in range(0,duration+1,2):
                    sec=j/24.
                    vel=v-Vector((0,0,9.81*sec))
                    keys(o,'location',[(t+j,loc+v*sec-Vector((0,0,4.905*sec*sec)))])
                    keys(o,'rotation_quaternion',[(t+j,vel.to_track_quat('Z','Y'))])
                    width=.092*(1.-.95*j/duration)
                    keys(o,'scale',[(t+j,(width,width,width*vel.length))])


def droplets():
    # 散水弁からの飛沫を重力で落とす。粒ごとの光沢と回転を速度から決める。
    water=bpy.data.materials.new("Liquid spray")
    water.use_nodes=True
    shader=water.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(.68,.82,.95,1.)
    shader.inputs["Roughness"].default_value=.21
    shader.inputs["Metallic"].default_value=.32
    for side in (-1,1):
        # 逆光は発射塔の手前の水滴に限定し、排煙を白飛びさせない。
        back=light('Water rim',hardware,(side*9.3,7.6,3.3),.84,(.69,.87,1.),
                   [(181,0),(199,1800),(217,2060),(238,620),(250,0)])
        back.data.volume_factor=.025
        edge=light('Clamp fill',hardware,(side*7.9,12.,3.4),1.2,(.71,.86,1.),
                   [(181,0),(199,395),(217,470),(238,160),(250,0)])
        edge.data.volume_factor=.02
        for n in range(45):
            a=184+n
            verts=[]
            faces=[]
            for i in range(47):
                x,y,z=(rng.gauss(0,.134),rng.gauss(0,.178),rng.gauss(0,.14))
                t=rng.uniform(.007,.029)
                j=len(verts)
                verts.extend([(x+t,y,z),(x,y+t,z),(x-t,y,z),(x,y-t,z),(x,y,z+t*2.6),(x,y,z-t*2.6)])
                for k in range(4):
                    faces.extend([(j+k,j+(k+1)%4,j+4),(j+(k+1)%4,j+k,j+5)])
            src=Vector((side*rng.uniform(3.58,3.8),rng.uniform(8.52,8.78),.13))
            o=mesh('Splash',hardware,src,water,verts,faces)
            vel=Vector((side*rng.uniform(5.42,6.16),rng.uniform(.33,1.5),rng.uniform(5.,5.96)))
            o.rotation_mode='QUATERNION'
            b=int(24*(vel.z+(vel.z**2+2.5506)**.5)/9.81)
            keys(o,'hide_render',[(0,True),(a,False),(a+b,True)])
            for j in range(0,b+2,2):
                t=j/24
                delta=Vector((0,0,9.81*t))
                keys(o,'location',[(a+j,src+t*(vel-delta*.5))])
                keys(o,'rotation_quaternion',[(a+j,(vel-delta).to_track_quat('Z','Y'))])
                keys(o,'scale',[(a+j,(.45+t*.98,)*3)])


def exhaust():
    steam=volume('LOX mist',density=1.65)
    cold=volume('Cryogenic vent',density=.71)
    cold.node_tree.nodes.get('Principled Volume').inputs['Color'].default_value=(.58,.79,1.,1.)
    dust=volume('Steam and dust',density=2.35)
    haze=bpy.data.materials.new('Cool searchlight mist')
    haze.use_nodes=True
    nt=haze.node_tree
    nt.nodes.clear()
    bs=nt.nodes.new('ShaderNodeVolumeScatter')
    nt.links.new(bs.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs['Volume'])
    bs.inputs['Color'].default_value=(.48,.76,1.,1.)
    keys(bs.inputs['Density'],'default_value',[(71,0.),(109,.026),(155,.038),(192,0.)])
    fire=volume('F1 flame',True)
    droplets()
    # 水膜と煤で強い鏡面反射が崩れる。離床後は前作の金属へ戻す。
    rim=objects['Trench rim'].data.materials
    rim[0]=rim[0].copy()
    tree=rim[0].node_tree
    out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    mix=tree.nodes.new('ShaderNodeMixShader')
    tree.links.new(out.inputs['Surface'].links[0].from_socket,mix.inputs[1])
    soot=tree.nodes.new('ShaderNodeBsdfDiffuse')
    soot.inputs['Color'].default_value=(.085,.059,.031,1.)
    tree.links.new(soot.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],out.inputs['Surface'])
    keys(mix.inputs[0],'default_value',[(185,0),(200,.99),(235,.99),(256,0)])
    spray('Trench rising vapor',steam,hardware,191,245,(0,-9,0),(0,-16,7),(17,7,6))
    spray('Trench lip steam',steam,hardware,192,247,(0,-6.6,-.75),(0,-7.1,.9),(9.9,2.2,1.55))
    light('Steam glint',hardware,(0,-10,4),3.,(.98,.84,.66),[(192,0),(211,7200),(231,4400),(243,0)])
    for i in range(5):
        bell=objects[f'F1 port {i}']
        o=box(f'Exhaust {i}',bell,(0,0,.15),fire,True)
        t=193+i%3
        keys(o,'hide_render',[(0,True),(t,False)])
        keys(o,'scale',[(t,(.86,.86,1)),(t+5,(2.53,2.53,16)),(210,(2.57,2.57,20)),
                        (240,(2.6,2.6,26)),(264,(2.55,2.55,20)),(282,(3.,3.,42))])
        light('Nozzle heat',bell,(0,0,-.86),1.6,(1.,.37,.085),
              [(t-1,0),(t+4,870),(220,920),(266,525),(282,17000)])
    light('Trench fire',hardware,(0,0,-2.),5.,(1.,.42,.12),[(192,0),(200,11500),(248,26400),(280,520000)])
    for side in (-1,1):
        for z,r,a in [(47,6.6,20),(82.8,4.5,24),(36,6.7,104),(14,6.75,105),(9,6.6,117),(8,6.6,147)]:
            vent=Vector((side*r*.79,-r*.62,z))
            rate=(3.5,-1.4,-3.7) if z>40 else (9.,-1.2,-8.)
            vec=Vector((rate[0]*side,*rate[1:]))
            spray('Oxygen boil-off',steam if z>40 else cold,stage[int(z>80)],a,a+56,vent,
                  vent+vec,(3.,3.,6.) if z>40 else (3.2,3.9,8.))
        for i in range(2):
            a=146+37*i
            spray('Deluge',steam,hardware,a,a+54,(side*8,-4,0),(side*13,1,4),(5.9,7.,4.7))
        spray('Backwash',dust,hardware,193,259,(side*8,-1.,0),(side*24,-.2,7),(7.5,7.8,8))
        spray('Boiling water',steam,hardware,200,249,(side*8,3.6,0),(side*13,4.5,2),(4.5,4.,2.7))
        # 視軸を開け、前の箱が薄れたあとに上空の煙へ引き継ぐ。
        for sign in (-1,1):
            cloud=spray('Cloud bank',dust,hardware,218,302,(side*11,sign*3,3),
                        (side*18,sign*12,34),(12,13,18))
            keys(cloud,'location',[(249,(side*15,sign*9,15)),(264,(side*14.7,sign*10.6,24))])
        light('Cool pad fill',hardware,(side*9,-7,4.6),2.1,(.38,.66,1.),
              [(81,0),(108,8900),(132,13700),(178,8800),(196,0)])
        light('Deluge fill',hardware,(side*9,3,2.4),2.1,(.67,.79,1.),
              [(189,0),(212,3100),(232,1800),(248,0)])
        cap=spray('Wind bank',dust,hardware,232,310,(-side*4,side*11,6),(-side*3,side*17,40),(10,10,14))
        keys(cap,'location',[(264,(-side*5,side*13.,27.))])
        for y in (-1,1):
            pos=(side*17,y*13,2.5)
            lamp=light('Deck search',hardware,pos,.45,(.64,.8,1.),
                  [(51,0),(85,21000),(124,114000),(180,67000),(210,3100)],
                  [(51,(0,0,31)),(110,(0,0,20)),(132,(0,0,9)),(164,(0,0,15))])
            lamp.data.spot_size=radians(8.4)
            if y<0:
                keys(lamp,'rotation_quaternion',[(f,(Vector((side*x,-9.,z))-Vector(pos)).to_track_quat('-Z','Y'))
                     for f,x,z in [(51,16.,25),(110,6.,21),(132,3.,14),(164,8.,21)]])
                keys(lamp.data,'energy',[(110,167000),(132,193000),(155,175000)])
                cone=box('Searchlight mist',lamp,(0,0,0),haze,True)
                cone.scale=(1.75,1.75,20)
                keys(cone,'hide_render',[(1,True),(71,False),(193,True)])
    spray('Whiteout',dust,hardware,266,319,(0,0,0),(0,0,11),(38,38,38))
    keys(s.view_settings,'exposure',[(1,0.),(37,0.),(117,-1.45),(150,-1.3),(192,-.4),(216,-.63),(264,-.92),(279,3.9),(287,9.),(288,9.)])


def halo():
    nt=bpy.data.node_groups.new('Exhaust diffusion','CompositorNodeTree')
    s.compositing_node_group=nt
    nt.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    render=nt.nodes.new('CompositorNodeRLayers')
    glow=nt.nodes.new('CompositorNodeGlare')
    glow.inputs['Type'].default_value='Fog Glow'
    glow.inputs['Quality'].default_value='High'
    glow.inputs['Threshold'].default_value=2.
    keys(glow.inputs['Strength'],'default_value',[(1,0),(35,.22),(192,.18),(210,.12),(265,.10),(286,.4)])
    out=nt.nodes.new('NodeGroupOutput')
    nt.links.new(render.outputs['Image'],glow.inputs[0])
    nt.links.new(glow.outputs[0],out.inputs[0])
    s.render.use_compositing=True


def save():
    check={}
    for f in [0,1,36,51,72,132,192,193,216,240,264,288]:
        s.frame_set(f)
        row=dict(matrix=[list(r) for r in cam.matrix_world],lens=cam.data.lens,shift_y=cam.data.shift_y,
                 stages=[o.matrix_world.translation.z for o in stage])
        if f<=1:
            ref=prior if f else prior['previous']
            row['error']=float(np.max(np.abs(np.subtract(row['matrix'],ref['camera_world']))))
            assert row['error']<1.e-5,row
        if f==51:
            for z in (88,63,36):
                arm=objects[f'Swing arm {z}.0']
                pts=loader._mesh_points([o for o in arm.children_recursive if o.type=='MESH'])
                print('ARM',z,np.linalg.norm(pts[:,:2]-[800,0],axis=1).min(),pts.min(axis=0),pts.max(axis=0))
        check[f]=row
    assert check[193]['matrix'][2][3]==check[240]['matrix'][2][3]
    (D/'entry_check.json').write_text(json.dumps(check,indent=2))
    s.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(D/'keys_iter_4.blend'))


inherit()
motion()
hardware_detail()
sparks()
exhaust()
halo()
save()
