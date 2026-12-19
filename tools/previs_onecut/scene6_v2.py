"""Scene06　旗の支持と月面への打ち込みを同じ座標で解く。"""
import bpy,bmesh,sys,random,json,hashlib
from pathlib import Path
from math import sin,cos,radians,pi,sqrt
import numpy as np
from mathutils import Vector as V,Matrix as M,Quaternion as Q
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import v2_asset_loader as loader
from v4.s02_skies import set_keys as keys,vector_node
from v4.s02_terrain import math_node,noise_texture,map_texture,pbr,ramp_texture,smoothstep as fade
from v4.blender_common import build_earth_planet
from functools import partial
D=ROOT/'assets/v2_gallery_models/_pipeline_runs/scene06'
CACHE=ROOT/'assets/motion_cache/scene06_p2_06_plant_flag.fbx'
plan=json.loads((D/'design_plan.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.frame_start=1
s.frame_end=192
s.render.fps=24
s.render.engine='CYCLES'
s.render.resolution_x=1280
s.render.resolution_y=720
s.render.resolution_percentage=100
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.04
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Vacuum')
s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.0003,.0004,.00065,1)
rng=random.Random(62026)
frames=range(1,193)
Z=V((0,0,1))
update=bpy.context.view_layer.update
report={}

def obj(name,data=None,parent=None,loc=(0,0,0)):
    o=bpy.data.objects.new(name,data)
    s.collection.objects.link(o)
    o.parent=parent
    o.location=loc
    return o

def material(name,color,rough=.55,metal=0):
    m,t,b=pbr(name)
    b.inputs['Base Color'].default_value=(*color,1)
    b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    return m

def asset(i,size):
    return loader.load_v2_asset(f'p2_{i:02}',target_size_m=size,ground=True,center_xy=True)

def meshes(o):
    return [x for x in o.children_recursive if x.type=='MESH']

def solid(o):
    update()
    for m in meshes(o):
        m.data.transform(m.matrix_world)
        m.parent=o
        m.matrix_basis=M.Identity(4)
    o.scale=(1,1,1)
    update()
    return meshes(o)[0]

def spline(points):
    x=points[:,0]
    y=points[:,1:]
    slope=np.diff(y,axis=0)/np.diff(x)[:,None]
    v=np.zeros_like(y)
    for j,(a,b) in enumerate(zip(slope,slope[1:]),1):
        v[j]=np.divide(2*a*b,a+b,where=a*b>0,out=np.zeros_like(a))
    for f in frames:
        i=max(0,np.searchsorted(x,f)-1)
        h=x[i+1]-x[i]
        t=(f-x[i])/h
        yield (y[i]*(1+2*t)+h*v[i]*t)*(1-t)**2+(y[i+1]*(3-2*t)-h*v[i+1]*(1-t))*t*t

def photography():
    global cam
    cam=s.camera=obj('Lunar camera',bpy.data.cameras.new('S06 36mm'))
    cam.data.sensor_width=36
    cam.data.clip_start=.015
    cam.data.clip_end=25000
    cam.rotation_mode='QUATERNION'
    guide=np.array([[f,*p,*a,l,r] for f,p,a,l,r in plan['camera']['guide']])
    guide[:3,4:7]=[[.79,-.54,0],[.61,-.41,0],[.39,-.27,0]]
    guide[3,1:8]=[1.12,-.81,.84,-.28,.326,0,31.5]
    guide[4,1:8]=[.965,-1.11,.88,-.27,.319,.049,33]
    guide[5,4:7]=[-.43,.015,.78]
    guide[5,1:4]=[.05,-3.23,1.09]
    for f,row in enumerate(spline(guide),1):
        p,a=V(row[:3]),V(row[3:6])
        q=(a-p).to_track_quat('-Z','Y')@Q(Z,radians(row[7]+(.08*sin(2*(f-84))*(1-fade(84,92,f)) if f>=84 else 0)))
        q.make_compatible(cam.rotation_quaternion)
        keys(cam,'location',[(f,p)])
        keys(cam,'rotation_quaternion',[(f,q)])
        keys(cam.data,'lens',[(f,row[6])])
    light=bpy.data.lights.new('Solar disc','SUN')
    light.energy=6.1
    light.angle=radians(.53)
    light.color=(1,.975,.934)
    sun=obj('Lunar noon',light)
    sun.rotation_euler=V((-.4,.916,-1.376)).to_track_quat('-Z','Y').to_euler()
    earth=build_earth_planet('Distant Earth',(29,300,42),7,ROOT)
    earth.visible_shadow=False
    t=earth.data.materials[0].node_tree
    for n in t.nodes:
        if n.type=='MATH': n.inputs[1].default_value=.48
    assert sum(n.type=='TEX_IMAGE' for n in t.nodes)==2

def lander():
    lm=obj('LM',loc=(-6.64,22.2,0))
    lm.rotation_euler.z=radians(-65)
    for i,size,p in [(1,3.8,(0,0,2.62)),(2,3.55,(0,0,1.14)),(4,3.05,(1.86,0,.21)),(5,1.22,(-.44,.32,5.66))]:
        item=asset(i,size)
        item.parent=lm
        item.location=p
    leg=asset(3,3.5)
    part=solid(leg)
    leg.parent=lm
    for v in part.data.vertices:
        x,y,z=v.co
        if z<.16 and x>.83:v.co.z-=.14*fade(.83,1.23,x)
    part.data.update()
    for j in range(4):
        foot=leg if not j else obj(f'LM support {j}',parent=lm)
        if j:obj(f'Strut {j}',part.data,foot)
        a=j*pi/2
        foot.rotation_euler.z=a+radians(58)
        foot.location=(2.21*cos(a)-.35*sin(a),2.21*sin(a)+.35*cos(a),-.057)

def depth(f):
    return .18*(1-fade(67,84,f))-.22*fade(84,90,f)+.004*fade(90,92,f)*(1-fade(92,95,f))

def flag():
    post=asset(8,2.4)
    mesh=solid(post).data
    mesh.transform(M.Translation((.582,0,0))@M.Rotation(-pi/2,4,'Z'))
    metal=material('Titanium',(.49,.5,.52),.32,.64)
    m,t,b=pbr('International expedition')
    tex=t.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(ROOT/'assets/textures_v4/tex_international_flag_clean.png'))
    tex.extension='EXTEND'
    t.links.new(tex.outputs[0],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.67
    mesh.materials.clear()
    mesh.materials.append(metal)
    mesh.materials.append(m)
    uv=mesh.uv_layers.active.data
    # 形の崩れた継ぎ手は布より下だけ外し、同じ軸に直管を通す。
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<1.305],context='VERTS')
    for v in bm.verts:
        v.co.z+=.196*(1-fade(1.30,2.36,v.co.z))
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-6,
                           plane_co=(0,0,1.564),plane_no=(0,0,1),clear_inner=True)
    bm.to_mesh(mesh)
    bm.free()
    bpy.ops.mesh.primitive_cone_add(vertices=96,radius1=.020,radius2=.036,depth=.031)
    collar=bpy.context.object
    collar.name='S06 ferrule'
    collar.parent=post
    collar.location.z=1.5535
    collar.data.materials.append(metal)
    for face in collar.data.polygons:face.use_smooth=len(face.vertices)==4
    bevel=collar.modifiers.new('Rounded lip','BEVEL')
    bevel.width=.0015
    bevel.segments=4
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=.016,depth=1.67)
    tube=bpy.context.object
    tube.name='S06 flag shaft'
    tube.parent=post
    tube.location.z=.835
    tube.data.materials.append(metal)
    for face in tube.data.polygons:face.use_smooth=len(face.vertices)==4
    uv=mesh.uv_layers.active.data
    mesh.update()
    for face in mesh.polygons:
        x,y,z=face.center
        face.material_index=int(.037<x<1.20 and 1.30<z<2.296)
        for k in face.loop_indices:
            x,y,z=mesh.vertices[mesh.loops[k].vertex_index].co
            uv[k].uv=((x-.038)/1.14,(z-1.54)/.75)
    for f in frames:
        keys(post,'location',[(f,(0,0,depth(f)))])
        keys(post,'rotation_euler',[(f,(0,0,.018*sin(.56*(f-88))*(1-fade(90,121,f)) if f>88 else 0))])
    return post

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
    wisp=name=='Vapor wisp highlights'
    p=advect.outputs[0]
    if wisp:p=V('ADD',p,(.67,.073,2.43))
    fbm=noise_texture(tree,p,5.3 if fire else 4.,5.,.63).outputs[0]
    cellular=new('ShaderNodeTexVoronoi')
    cellular.inputs['Scale'].default_value=6.
    link(p,cellular.inputs['Vector'])
    noise=M('ADD',M('MULTIPLY',M('SUBTRACT',.5,fbm),.87),M('MULTIPLY',M('SUBTRACT',cellular.outputs['Distance'],.52),.19))
    if not fire:
        r=V('DISTANCE',tc,(.5,.5,.5))
        surface=M('ADD',r,noise)
        mask=M('MULTIPLY',ramp(surface,.375,.288) if wisp else ramp(surface,.4,.29),ramp(r,.5,.395))
        edge=M('MULTIPLY',ramp(surface,.11,.28),ramp(fbm,.40,.56))
        gain=M('ADD',.38,M('MULTIPLY',edge,3.3 if wisp else 2.8))
        gain.node.name='Rim light'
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


def cloud():
    def steam(name,peak,glow):
        mist=volume(name,density=34)
        t=mist.node_tree
        node=next(n for n in t.nodes if n.type=='PRINCIPLED_VOLUME')
        d=node.inputs['Density'].links[0].from_socket
        keys(d.node.inputs[1],'default_value',[(1,60),(19,27),(30,peak),(50,.6),(56,0)])
        node.inputs['Emission Color'].default_value=(1,.96,.888,1)
        radiance=math_node(t,'MULTIPLY',d,t.nodes['Rim light'].outputs[0])
        gain=math_node(t,'MULTIPLY',radiance,.3)
        keys(gain.node.inputs[1],'default_value',[(1,2.1),(12,1.35),(30,glow),(50,.08)])
        t.links.new(gain,node.inputs['Emission Strength'])
        return mist
    fog=steam('Launch vapor',6.,.52)
    haze=box('Vapor transition',cam,(0,0,-.48),fog)
    haze.scale=(.53,.35,.235)
    keys(haze,'location',[(1,(0,0,-.48)),(15,(-.02,.01,-.48)),(30,(-.258,.127,-.48)),(56,(-.61,.24,-.48))])
    for prop in ['hide_render','hide_viewport']:keys(haze,prop,[(1,False),(56,True)])
    smaller=box('Vapor wisp',cam,(0,0,-.58),steam('Vapor wisp highlights',9.8,.87))
    smaller.scale=(.29,.25,.19)
    keys(smaller,'location',[(1,(0,0,-.58)),(30,(-.092,.092,-.58)),(56,(-.56,.29,-.58))])
    for prop in ['hide_render','hide_viewport']:keys(smaller,prop,[(1,False),(56,True)])
    keys(s.view_settings,'exposure',[(1,9),(3,9),(12,4.4),(23,.85),(30,.05),(46,0.)])

def sample_clip():
    assert hashlib.sha256(CACHE.read_bytes()).hexdigest()==json.loads((D/'motion_source.json').read_text())['sha256']
    bpy.ops.import_scene.fbx(filepath=str(CACHE))
    arm=next(o for o in s.objects if o.type=='ARMATURE')
    report['clip']=list(arm.animation_data.action.frame_range)
    samples={}
    for f in range(1,73):
        s.frame_set(f)
        samples[f]={p.name.split(':')[-1]:p.matrix_basis.to_quaternion() for p in arm.pose.bones}
    bpy.data.batch_remove(ids=list(s.objects))
    bpy.data.orphans_purge(do_recursive=True)
    s.frame_set(1)
    return samples

def wrap(body,hand,pivot,wrist):
    # 厚手の手袋をレスト空間で直管に沿わせる。手首と各指の既存ウェイトを維持。
    mat=body.matrix_world
    inv=mat.inverted()
    surface={}
    for v in body.data.vertices:
        delta=mat@v.co-pivot
        if delta.length>.244:continue
        x,y,z=Q(Z,.31)@(wrist+hand@delta)
        if x<-.095:continue
        thumb=sum(g.weight for g in v.groups if 'Thumb' in body.vertex_groups[g.group].name)
        influence=fade(-.093,-.028,x)
        u=x+.021+.046*fade(.012,.068,-z)
        theta=max(0,u/.033)
        radius=.0164+.77*max(0,y+.45*max(0,x)-.019)
        a=radius*sin(theta)+min(0,u)
        b=radius*cos(theta)
        c=z+.008*fade(.032,.07,-z)
        if thumb>.01:
            f=fade(.075,.74,thumb)
            a+=(x+.012-a)*f
            b+=(min(-.01655,y-.008)-b)*f
            c+=(z+.022-c)*f
        local=V((x,y,z)).lerp(V((a,b,c)),influence)
        rho=local.xy.length
        if rho<.01655 and x>-.067:local.xy*=.01655/max(rho,.00001)
        surface[v.index]=local.copy()
    # 指の三角面の辺も直管を横切らないよう、両端を最小限だけ外へ逃がす。
    for _ in range(3):
        for edge in body.data.edges:
            i,j=edge.vertices
            if i not in surface or j not in surface:continue
            a,b=surface[i].xy,surface[j].xy
            v=b-a
            h=a+v*min(1,max(0,-a.dot(v)/max(1e-12,v.length_squared)))
            if h.length<.01649:
                delta=h.normalized()*(.01649-h.length)
                for k in (i,j):surface[k].xy+=delta
    for i,local in surface.items():
        body.data.vertices[i].co=inv@(pivot+hand.inverted()@(Q(Z,-.31)@local-wrist))
    body.data.update()

def patch(body):
    mat,t,b=pbr('Expedition insignia')
    tex=t.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(ROOT/'assets/textures_v4/tex_international_flag_clean.png'),check_existing=True)
    tex.extension='EXTEND'
    t.links.new(tex.outputs[0],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.79
    m=body.data
    m.materials.append(mat)
    uv=m.uv_layers.active.data
    matIndex=len(m.materials)-1
    for face in m.polygons:
        x,y,z=body.matrix_world@face.center
        shoulder=.229<y<.36 and -.002<x<.166 and 1.342<z<1.448 and y+.81*z>1.385
        chest=x>.202 and ((y+.124)/.039)**2+((z-1.33)/.04)**2<1
        if shoulder or chest:
            face.material_index=matIndex
            for i in face.loop_indices:
                x,y,z=body.matrix_world@m.vertices[m.loops[i].vertex_index].co
                uv[i].uv=((.161-x)/.153,(z-1.344)/.099) if shoulder else ((y+.164)/.08,(z-1.297)/.067)

def crew():
    samples=sample_clip()
    root=asset(6,1.84)
    arm=next(o for o in root.children_recursive if o.type=='ARMATURE')
    arm.animation_data_clear()
    body=meshes(root)[0]
    bm=bmesh.new()
    bm.from_mesh(body.data)
    hide=[]
    for v in bm.verts:
        x,y,z=body.matrix_world@v.co
        if z>1.477 and x>-.125 and abs(y)<.207: hide.append(v)
    bmesh.ops.delete(bm,geom=hide,context='VERTS')
    bm.to_mesh(body.data)
    bm.free()
    patch(body)
    helmet=asset(7,.448)
    shell=solid(helmet)
    shell.data.transform(M.Translation((0,0,-.204))@M.Rotation(pi,4,'Z'))
    helmet.rotation_mode='QUATERNION'
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128,ring_count=80,radius=1)
    visor=bpy.context.object
    visor.name='Gold visor'
    visor.parent=helmet
    visor.location=(.077,0,.018)
    visor.scale=(.159,.162,.143)
    for face in visor.data.polygons:face.use_smooth=True
    visor.data.materials.append(material('Amber mirror',(.87,.39,.063),.127,.972))
    root.rotation_euler.z=radians(-65)
    root.location=(-.602,.155,-.004)
    update()
    A=arm.matrix_world.copy()
    bones={p.name.split(':')[-1]:p for p in arm.pose.bones}
    rest={k:A@p.bone.matrix_local for k,p in bones.items()}
    R=lambda k:rest[k].to_quaternion()
    P=lambda k:rest[k].translation.copy()
    B={k:p.rotation_quaternion.copy() for k,p in bones.items()}
    IK=[]
    H='LeftHand'
    U='LeftArm'
    L='LeftForeArm'
    x=(P(H+'Middle1')-P(H)).normalized()
    y=(P(H+'Index1')-P(H+'Pinky1')).cross(x).normalized()
    hand=M((x,y,x.cross(y))).to_quaternion()
    # 手首から指へ向かう軸をX、親指の向きを上に合わせる。
    roll=Q(Z,-.31)
    wrist=roll@(V((-.002,.038,0))-hand@(P(H+'Middle1')-P(H)))
    hand=roll@hand
    wrap(body,hand,P(H),wrist)
    lengths=((P(L)-P(U)).length,(P(H)-P(L)).length)
    report['arm_m']=lengths
    for f in frames:
        phase=fade(64,90,f)*(1-fade(90,132,f))
        lift=fade(130,178,f)
        t=25+5*fade(25,76,f)+8*fade(76,90,f)+17*fade(90,128,f)+16*fade(128,192,f)
        k=int(t)
        def clip(b,g):
            q=samples[k][b].slerp(samples[k+1][b],t-k)
            q.make_compatible(samples[65][b])
            return Q().slerp(samples[65][b].inverted()@q,g)
        def pose(b,q):
            q.make_compatible(B[b])
            B[b]=q.copy()
            bones[b].rotation_mode='QUATERNION'
            keys(bones[b],'rotation_quaternion',[(f,q)])
        d=Q()
        for b in ('Spine','Spine1','Spine2','RightShoulder','RightArm','RightForeArm'):
            q=clip(b,.24 if b.startswith('Spine') else .18)
            if b=='Spine':q=R(b).inverted()@Q((0,1,0),.109*phase+.015)@R(b)@q
            if b=='RightArm':q=R(b).inverted()@Q((.423,-.906,0),.36)@R(b)@q
            if b=='RightForeArm':q=R(b).inverted()@Q((.906,.423,0),.4)@R(b)@q
            pose(b,q)
            if b.startswith('Spine'):
                pivot=P(b)
                if b=='Spine':p=pivot
                else:p+=d@(pivot-old)
                d=d@R(b)@q@R(b).inverted()
                old=pivot
        neck=p+d@(P('Neck')-old)
        turn=Q(Z,radians(20-45*lift))@Q((.905,.423,0),radians(12-16*lift))
        pose('Neck',R('Neck').inverted()@turn@R('Neck')@clip('Neck',.05))
        keys(helmet,'location',[(f,neck+d@turn@(P('Head')-P('Neck')))])
        h=d@turn@Q(Z,radians(-65))
        h.make_compatible(helmet.rotation_quaternion)
        keys(helmet,'rotation_quaternion',[(f,h)])
        shoulder=p+d@(P(U)-old)
        target=wrist+Z*(1.415+depth(f))
        a,c=lengths
        line=target-shoulder
        length=line.length
        IK.append(length)
        n=line.normalized()
        axis=V((.12,.62,-1))
        lateral=(axis-axis.dot(n)*n).normalized()
        m=(a*a-c*c+length**2)/(2*length)
        elbow=shoulder+n*m+lateral*sqrt(max(0,a*a-m*m))
        du=(P(L)-P(U)).rotation_difference(elbow-shoulder)
        dl=(P(H)-P(L)).rotation_difference(target-elbow)
        for b,parent,q in ((U,d,du),(L,du,dl),(H,dl,hand)):
            pose(b,R(b).inverted()@parent.inverted()@q@R(b))
    report['reach_m']=[min(IK),max(IK)]
    assert max(IK)<sum(lengths)
    s.frame_set(90)
    report['hand_error_m']=((arm.matrix_world@bones[H].head)-(wrist+Z*(1.415+depth(90)))).length
    print('CREW',report,flush=True)
crew();photography();cloud();flag();lander()

def height(x,y):
    r=np.hypot(x,y)
    clip=lambda t:np.clip(t,0.,1.)
    h=0
    for wave,amp in ((.047,.0033),(.14,.0077),(.43,.016),(1.3,.025),(3.8,.09),(12,.38),(39,1.4),(107,4.5)):
        a=2*pi/wave
        h+=amp*(np.sin(a*(x+.19*y))*np.cos(a*(.72*y-.18*x))+.33*np.cos(a*(1.33*y-.8*x)))*clip(r/wave)
    for a,b,c in ((.65,-.49,.106),(.34,-.49,.066),(.216,.08,.049),(.107,-.148,.038),(.48,-.39,.089),(.14,.48,.115),(.78,-.35,.05),(-.18,.93,.32),(.89,-1.56,.53),(-2.02,.46,.99),(5,4,1.7),(1,9,2.7)):
        u=np.hypot(x-a,y-b)/c
        h+=c*(.067*np.exp(-((u-.94)/.22)**2)-.195*np.maximum(0,1-u**2)**2)
    return h*clip((r-.11)/.16)*clip((np.hypot(x+.57,y-.08)-.425)/.22)*clip((np.hypot(x+6.64,y-22.2)-4.35)/3)

def ground():
    axis=np.r_[np.arange(.012,3,.012),np.geomspace(3,160,235)]
    axis=np.r_[-axis[::-1],0,axis]
    x,y=np.meshgrid(axis,axis)
    n=len(axis)
    z=height(x,y)
    verts=np.stack([x,y,z],2).reshape(-1,3)
    p=np.arange(n*n).reshape(n,n)[:-1,:-1].ravel()
    faces=np.stack([p,p+1,p+n+1,p+n],1)
    mesh=bpy.data.meshes.new('Regolith')
    mesh.from_pydata(verts.tolist(),[],faces.tolist())
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    mesh.update()
    obj('Mare Tranquillitatis',mesh)
    mat,t,bs=pbr('Lunar basalt')
    mesh.materials.append(mat)
    new=t.nodes.new
    link=t.links.new
    N=partial(math_node,t)
    pos=new('ShaderNodeNewGeometry').outputs['Position']
    def noise(scale):return noise_texture(t,pos,scale,5,.65).outputs[0]
    layer=noise(2.45)
    fine=noise(96)
    grains=new('ShaderNodeTexVoronoi')
    grains.inputs['Scale'].default_value=427
    link(pos,grains.inputs[0])
    g=grains.outputs['Distance']
    mix=N('ADD',N('MULTIPLY',layer,.5),N('MULTIPLY',fine,.5))
    link(ramp_texture(t,mix,[(.31,(.038,.04,.045)),(.52,(.155,.161,.17)),(.68,(.475,.485,.494))]),bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.94
    last=None
    for src,d,a in [(fine,.0035,.62),(g,.0011,.41)]:
        bump=new('ShaderNodeBump')
        bump.inputs['Distance'].default_value=d
        bump.inputs['Strength'].default_value=a
        link(src,bump.inputs['Height'])
        if last:link(last,bump.inputs['Normal'])
        last=bump.outputs[0]
    link(last,bs.inputs['Normal'])

def stones():
    prototypes=[]
    for i,size in enumerate((1.8,1.4,.7,.5,.3),9):
        root=asset(i,size)
        part=solid(root)
        data=part.data
        data.transform(M.Scale(1/size,4))
        # 小礫は画像を共有しつつ、複製前に面を落とす。
        reduced=part.modifiers.new('Distant basalt','DECIMATE')
        reduced.ratio=min(.99,4900/len(data.polygons))
        update()
        simple=bpy.data.meshes.new_from_object(part.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        part.modifiers.clear()
        prototypes.append(simple)
        root.location=(i*5-57,18+2*i,-.4)
        root.scale=(size,)*3
    for j in range(940):
        angle=rng.uniform(0,2*pi)
        if j<44:
            x,y=rng.uniform(.46,.88),rng.uniform(-.59,-.31)
            size=rng.uniform(.009,.056)
        elif j<310:
            x,y=rng.uniform(-.5,1.2),rng.uniform(-.86,1.14)
            size=.005+.06*rng.random()**4
        else:
            r=rng.uniform(1,6) if j<620 else rng.uniform(6,27)
            x,y=cos(angle)*r,sin(angle)*r
            size=(.02+.16*rng.random()**3)*(r/3)**1.22
        if np.hypot(x,y)<.055 or np.hypot(x+.57,y-.08)<.39 or np.hypot(x+6.64,y-22.2)<4.5:continue
        rock=obj(f'Basalt {j}',rng.choice(prototypes),loc=(x,y,height(x,y)-size*rng.uniform(.09,.33)))
        rock.rotation_euler=(rng.uniform(-.2,.2),rng.uniform(-.2,.2),rng.uniform(0,2*pi))
        rock.scale=(size,)*3

def impact():
    bm=bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1)
    data=bpy.data.meshes.new('Ejecta')
    bm.to_mesh(data)
    bm.free()
    data.materials.append(material('Fractured basalt',(.34,.337,.33),.9))
    for i in range(485):
        a=rng.uniform(0,2*pi)
        r=rng.uniform(.022,.064)
        vx=rng.uniform(.25,1.3)
        vz=rng.uniform(.18,.73)
        f0=rng.randint(84,88)
        scale=.00063+.0033*rng.random()**3
        grain=obj(f'Ejecta {i}',data)
        keys(grain,'scale',[(f0-1,(0,)*3),(f0,(scale,scale*1.2,scale*.86))])
        for f in range(f0,115):
            t=(f-f0)/24
            x,y=(r+t*vx)*cos(a),(r+t*vx)*sin(a)
            z=vz*t-.81*t*t
            bed=height(x,y)
            keys(grain,'location',[(f,(x,y,max(z,bed)))])
            if f>f0 and z<=bed:break

def dust():
    gen=np.random.default_rng(4405)
    n=8700
    direction=np.array([-.31,.89,1.86,2.91,4.12,5.36])
    k=gen.integers(0,len(direction),n)
    heading=direction[k]+gen.normal(0,.148,n)
    speed=gen.uniform(.45,1.25,n)
    rise=np.array([.71,.44,.34,.57,.38,.66])[k]*speed+gen.normal(0,.039,n)
    initial=gen.uniform(.022,.042,n)
    birth=gen.integers(84,88,n)
    near=np.arange(n)>=4300
    speed[near]*=gen.uniform(.15,.49,near.sum())
    rise[near]*=gen.uniform(.21,.57,near.sum())
    rise=np.clip(rise,.076,.73)
    w=gen.uniform(.00025,.00081,n)
    grain=np.array([[1,0,-.35],[-.5,.86,-.35],[-.5,-.86,-.35],[0,0,1.1]])[None,:,:]*w[:,None,None]
    rot=np.stack([np.array(Q(tuple(v),a).to_matrix()) for v,a in zip(gen.normal(size=(n,3)),gen.uniform(0,2*pi,n))])
    grain=grain@rot
    tris=np.array([[0,2,1],[0,1,3],[1,2,3],[2,0,3]])[None,:,:]+np.arange(n)[:,None,None]*4
    data=bpy.data.meshes.new('Ballistic dust fan')
    data.from_pydata(np.zeros((n*4,3)).tolist(),[],tris.reshape(-1,3).tolist())
    for j,v in enumerate((.114,.164,.204,.283,.352)):
        data.materials.append(material(f'Dust grains {j}',(v,v*.99,v*.955),.94))
    data.polygons.foreach_set('material_index',np.repeat(gen.integers(0,5,n,dtype=np.int32),4))
    fan=obj('Dust fan',data)
    fan.shape_key_add(name='Dormant')
    land=np.full((n,3),np.nan)
    for f in range(84,116):
        t=np.maximum((f-birth)/24,0.)
        radius=initial+speed*t
        x,y=radius*np.cos(heading),radius*np.sin(heading)
        z=rise*t-.81*t*t
        h=height(x,y)
        xyz=np.stack([x,y,z],axis=1)
        stop=(z<=h)&(t>0)&np.isnan(land[:,2])
        land[stop]=xyz[stop]
        land[stop,2]=h[stop]
        xyz=np.where(np.isnan(land),xyz,land)
        points=xyz[:,None,:]+grain*(f>=birth)[:,None,None]
        key=fan.shape_key_add(name=f'Dust {f}',from_mix=False)
        key.data.foreach_set('co',points.flatten().astype('f'))
        keys(key,'value',[(f-1,0.),(f,1.)]+([(f+1,0.)] if f<115 else []))

    report['grains']=n
    report['landed_by_115']=int(np.isfinite(land[:,2]).sum())
    assert np.isfinite(land).all()
dust()

ground()
stones()
impact()
s.frame_set(1)
bpy.data.orphans_purge(do_recursive=True)
(D/'assembly.json').write_text(json.dumps(report,indent=2))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'keys_iter_4.blend'),compress=True)
