"""Scene07。月と船の姿勢をバイザーの剛体座標でそろえ、同一レンズで連続撮影。

tools/previs_onecut から実行。D は assets/v2_gallery_models/_pipeline_runs/scene07。
B は Blender 5.3.1。scene06 本番、end_state.json、動作キャッシュを利用。
下記は合格版を新しい作業場所で再現する手順。既存の試写連番を流用しないこと。

"$B" -b "$D/../scene06/colab_bundle/scene06.blend" -P scene7_v2.py
"$B" -b "$D/motion_iter_2.blend" -P previs_preview.py -- preview_2
python3 previs_encode.py "$D" 2 132
"$B" -b "$D/motion_iter_2.blend" -P scene7_metrics.py -- 2
"$B" -b "$D/motion_iter_2.blend" -P scene7_contact.py -- 2
"$B" -b "$D/motion_iter_2.blend" -P previs_preview.py -- originals_2 $(seq 42 2 86)
python3 scene7_sheets.py 2
"$B" -b "$D/motion_iter_2.blend" -P previs_preview.py -- reverse_2 264 $(seq 263 -2 1)
"$B" -b --factory-startup -P scene7_spectrum.py -- 2
"$B" -b "$D/motion_iter_2.blend" -P previs_pack.py -- pack
"$B" -b "$D/colab_bundle/scene07.blend" -P previs_pack.py -- verify
"""
from pathlib import Path
from math import radians,pi,log,exp,cos,sin,atan2
from functools import partial
import bpy,bmesh,numpy as np,sys,json,hashlib
from mathutils import Vector as V,Matrix as M,Quaternion as Q
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import scene1_v2 as first
import scene1_v2_plan as P
import aurora_assembly_v2 as A
import v2_asset_loader as loader
from v4.s02_skies import set_keys as keys,vector_node
from v4.s02_terrain import math_node,map_texture,pbr,ramp_texture
D=ROOT/'assets/v2_gallery_models/_pipeline_runs/scene07'
D.mkdir(exist_ok=True,parents=True)
prior=json.loads((D.parent/'scene06/end_state.json').read_text())
CACHE=ROOT/'assets/motion_cache/scene07_p3_04_pilot.fbx'
s=bpy.context.scene
cam=s.camera
objects=s.objects
Z=V((0,0,1))
X=V((1,0,0))
Y=V((0,1,0))
ease=P.ease
update=bpy.context.view_layer.update
report={}
visor=objects['Gold visor']
shell=visor.parent
lunar=set(objects)
def key(o,attr,f,value):
    setattr(o,attr,value)
    o.keyframe_insert(attr,frame=f)

def switch(o,f,visible):
    for attr in ('hide_render','hide_viewport'):
        key(o,attr,f-1,visible)
        key(o,attr,f,not visible)

def inherit():
    global L,arrival
    with open(bpy.data.filepath,'rb') as stream:
        assert hashlib.file_digest(stream,'sha256').hexdigest()==prior['packed_sha256']
    for action in bpy.data.actions:
        for curve in first._fcurves(action):
            for k in curve.keyframe_points:
                k.co.x-=191
                k.handle_left.x-=191
                k.handle_right.x-=191
            curve.update()
    s.frame_start=1
    s.frame_end=264
    s.frame_set(1)
    L=shell.matrix_world.copy()
    arrival=cam.matrix_world.copy()
    for o in lunar-{shell,visor,*shell.children_recursive}:
        if o.type in ('MESH','LIGHT') and not o.hide_render:switch(o,49,False)
    s.frame_set(1)
    assert np.allclose(np.array(L),prior['helmet']['world'],rtol=0,atol=1e-6)
    print('MOON',L,flush=True)

def sample():
    from scene7_state import MOTION_SHA
    with open(CACHE,'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==MOTION_SHA
    base=set(objects)
    bpy.ops.import_scene.fbx(filepath=str(CACHE))
    imported=set(objects)-base
    arm=next(o for o in imported if o.type=='ARMATURE')
    clip={}
    for f in range(1,73):
        s.frame_set(f)
        clip[f]={p.name.split(':')[-1]:p.matrix_basis.to_quaternion() for p in arm.pose.bones}
    bpy.data.batch_remove(ids=list(imported))
    s.frame_set(1)
    return clip

def local_object(name,data,pos):
    o=bpy.data.objects.new(name,data)
    ship.collection.objects.link(o)
    o.parent=ship.root
    o.location=V(pos)/scale
    o.scale=(1/scale,)*3
    return o

def box(name,pos,size,mat):
    data=bpy.data.meshes.new(name)
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1)
    bm.to_mesh(data)
    bm.free()
    data.transform(M.Diagonal((*size,1)))
    data.materials.append(mat)
    o=local_object(name,data,pos)
    bevel=o.modifiers.new('Edge bevel','BEVEL')
    bevel.width=min(.017,min(size)*.22)
    bevel.segments=3
    return o

def pilot():
    global ship,scale,win,W,B,G,anchor,cosmos,hull
    motion=sample()
    ship=A.build_aurora(36,interior='light')
    scale=ship.info['scale']
    A.animate_nav_lights(ship,1,264,24)
    win=objects['AUR_glass_aft_flank_1']
    W=V(np.mean([win.matrix_world@v.co for v in win.data.vertices],axis=0))
    hull=A._hull_bvh(ship.parts['p3_01_cockpit_hull'])
    root=loader.load_v2_asset('p3_04',name='S07 Pilot',target_size_m=1.80,ground=True,center_xy=True,collection=ship.collection)
    arm=next(o for o in root.children_recursive if o.type=='ARMATURE')
    arm.animation_data_clear()
    body=next(o for o in root.children_recursive if o.type=='MESH')
    bm=bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if (body.matrix_world@v.co).z>1.492],context='VERTS')
    bm.to_mesh(body.data)
    bm.free()
    root.rotation_euler.z=pi/2
    update()
    bones={b.name.split(':')[-1]:b for b in arm.pose.bones}
    def rotate(b,world):
        rest=(arm.matrix_world@bones[b].bone.matrix_local).to_quaternion()
        pb=bones[b]
        pb.rotation_mode='QUATERNION'
        pb.rotation_quaternion=rest.inverted()@world@rest
    for side,t in [('Left',1),('Right',-1)]:
        rotate(side+'UpLeg',Q(X,radians(78)))
        rotate(side+'Leg',Q(X,radians(-64)))
        rotate(side+'Foot',Q(X,radians(-14)))
        rotate(side+'Arm',Q(Y,radians(-t*26))@Q(X,radians(16)))
        rotate(side+'ForeArm',Q(X,radians(62)))
        rotate(side+'Hand',Q(X,radians(-14)))
        for digit in ('Index','Middle','Ring','Pinky'):
            for j in (1,2,3):rotate(side+'Hand'+digit+str(j),Q(Y,radians(t*15)))
    rotate('Spine',Q(Z,radians(-18)))
    update()
    # 右舷を見る開始姿勢。小さなピッチ変化は実リグの生成動作を残し、ヨー角を窓の位置へ補正。
    N=Q(Z,radians(14))@Q(Y,radians(-13))
    eye=W-(N@X)*.605
    neck=arm.matrix_world@bones['Neck'].head
    root.location=eye-neck-N@V((.043,0,.14))
    root.parent=ship.root
    root.location/=scale
    root.scale/=scale
    update()
    neck=arm.matrix_world@bones['Neck'].head
    B={}
    for f in range(49,127):
        t=.494*ease(50,82,f)+.506*ease(90,126,f)
        k=round(1+t*71)
        delta=Q()
        for b in ('Spine2','Neck','Head'):
            src=motion[1][b].inverted()@motion[k][b]
            R=(arm.matrix_world@bones[b].bone.matrix_local).to_quaternion()
            delta=delta@R@src@R.inverted()
        turn=Q(Z,radians(14+66*t))@Q(Y,radians(-13+12*t))@delta
        B[f]=M.Translation(neck+turn@V((.043,0,.14)))@turn.to_matrix().to_4x4()
        rel=Q(Z,radians(18))@turn@Q(Z,-pi/2)
        for b,amount in [('Neck',.58),('Head',.42)]:
            rotate(b,Q().slerp(rel,amount))
            bones[b].keyframe_insert('rotation_quaternion',frame=f)
    G=L@B[49].inverted()
    m=V(P.MARS_DIR)
    right=m.cross(Z).normalized()
    anchor=M((right,m,right.cross(m))).transposed().to_4x4()
    cosmos=G@anchor.inverted()
    s.frame_set(49)
    H=arm.matrix_world@bones['Hips'].head
    hands=[arm.matrix_world@bones[side+'HandMiddle1'].head for side in ('Left','Right')]
    report.update(eye=list(eye),hips=list(H),hands=[list(v) for v in hands],window=list(W),registration=[list(r) for r in G])
    print('CABIN',report,flush=True)
    interior(H,hands)

def interior(hips,hands):
    seat=objects['cabin_seat']
    seat.rotation_euler.z+=pi
    seat.scale*=1.32
    update()
    p=A._pts(seat)
    offset=(hips-V((0,0,.124)))-V(((p[:,0].min()+p[:,0].max())/2,(p[:,1].min()+p[:,1].max())/2,p[:,2].min()+.36))
    seat.location+=(offset+V((0,-.06,-.074)))/scale
    graphite=A._mat('Cabin deck',(.048,.062,.073),.34,.38)
    box('Seat pedestal',hips-V((0,0,.75)),(.42,.47,.658),graphite)
    for j,y in enumerate([14.02,14.69]):box(f'Deck socket {j}',(.185,y,-1.2+.07*j),(.14,.144,.42-.14*j),graphite)
    box('Cabin floor',(.084,14.28,-1.015),(.795,1.58,.077),graphite)
    box('Instrument support',(.125,15.398,-.739),(.139,.093,.546),graphite)
    box('Instrument beam',(.125,15.15,-.979),(.149,.636,.067),graphite)
    box('Instrument pad',(.251,15.36,.1042),(.451,.241,.015),graphite)
    console=objects['cabin_console']
    console.scale*=.78
    console.scale.y*=.264
    update()
    center=(hands[0]+hands[1])*.5
    p=A._pts(console)
    delta=center+V((-.088,.355,-.036))-V((p[:,0].mean(),p[:,1].min(),p[:,2].max()))
    console.location+=delta/scale
    screen=objects['AUR_console_screen']
    screen.data.transform(M.Translation(center+V((-.088,.445,-.031)))@M.Scale(.573,4)@M.Translation(-V(np.mean([screen.matrix_world@v.co for v in screen.data.vertices],axis=0)))@screen.matrix_world)
    screen.scale=(1/scale,)*3
    for i,h in enumerate(hands):
        box(f'Arm support {i}',h+V((0,.04,-.1259 if i==0 else -.1286)),(.14,.306,.065),graphite)
        base=h+V((0,.10,-.065))
        box(f'Arm joint {i}',(base.x,base.y,-.224),(.063,.063,.438),graphite)
        box(f'Arm rail {i}',(base.x,(base.y+14.58)/2,-.43),(.063,base.y-14.58+.069,.068),graphite)
        box(f'Arm tie {i}',((base.x+hips.x)/2,14.58,-.43),(abs(base.x-hips.x)+.069,.069,.068),graphite)
    alloy=A._mat('Wing alloy',(.34,.33,.30),.73,.32)
    for side,d in [('L',-1),('R',1)]:
        for prefix in ('wing_aft_','nav_aft_'):
            objects[prefix+side].location.z+=.603/scale
        for k,y,z,start,end in [('fwd',8.89,0,1.553,2.052),('aft',-4.96,.61,1.504,2.107)]:
            box(f'Root mount {k}_{side}',(d*(start+end)*.5,y,z),(end-start,.265,.224),alloy)
            box(f'Root band {k}_{side}',(d*(end-.155),y,z),(.066,.292,.251),graphite)
    light=objects['AUR_cabin_fill']
    light.location=(W+V((-.36,.27,.17)))/scale
    keys(light.data,'energy',[(49,0.),(58,2.5),(65,15.),(97,17.)])
    light.data.specular_factor=.06
    light.data.shadow_soft_size=.17
    cyan=A._mat('Instrument cyan',(.022,.078,.086),emission=(.08,.71,.89),strength=2.8)
    box('Canopy cross member',(-.645,14.68,1.012),(.107,1.82,.119),graphite)
    for j,y in enumerate([14.12,14.48,14.84,15.20]):
        box(f'Display rail {j}',(-.589,y,.989),(.012,.198,.016),cyan)
    li=bpy.data.lights.new('Cyan cabin rim','POINT')
    keys(li,'energy',[(49,0.),(58,1.5),(67,9.),(96,14.)])
    li.color=(.09,.72,1)
    li.shadow_soft_size=.22
    local_object('Cyan rim',li,(-.35,14.37,.67))
    for glass in ship.glass:
        m=glass.data.materials[0].copy()
        glass.data.materials[0]=m
        m.surface_render_method='BLENDED'
        t=m.node_tree
        tr=next(n for n in t.nodes if n.type=='BSDF_TRANSPARENT')
        keys(tr.inputs[0],'default_value',[(49,(1,1,1,1)),(61,(1,1,1,1)),(76,(.83,.89,.95,1))])
        mix=next(n for n in t.nodes if n.type=='MIX_SHADER')
        fresnel=mix.inputs[0].links[0].from_socket
        reflect=math_node(t,'MULTIPLY',fresnel,.32)
        keys(reflect.node.inputs[1],'default_value',[(49,0.),(61,0.),(76,.31)])
        t.links.new(reflect,mix.inputs[0])

def trim():
    # 殻の実断面と金面の二次曲面から楕円形のシールと金属保持環を作る。
    from mathutils.bvhtree import BVHTree
    hood=next(o for o in shell.children if o.type=='MESH' and o!=visor)
    bvh=BVHTree.FromObject(hood,bpy.context.evaluated_depsgraph_get())
    ry,rz=.117,.083
    def x_gold(y,z):
        return .077+.159*max(0,1-(y/.162)**2-(z/.143)**2)**.5
    def x_shell(y,z):
        p=bvh.ray_cast(V((1,y,z+.018)),V((-1,0,0)))[0]
        return p.x if p else .134
    for obj in [visor,hood]:
        obj.shape_key_add(name='Arrival')
        keydata=obj.shape_key_add(name='Seat in seal')
        for point in keydata.data:
            p=obj.matrix_basis@point.co
            y,z=p.y,p.z-.018
            r=((y/ry)**2+(z/rz)**2)**.5
            if p.x<.10:continue
            if obj==visor:
                if r<1:continue
                p.x-=.045*ease(1.,1.16,r)
            elif r<1.12:
                p.x-=max(0,p.x-x_gold(y,z)+.004)*(1-ease(1.,1.12,r))
            point.co=obj.matrix_basis.inverted()@p
        keys(keydata,'value',[(1,0.),(10,1.)])
    mat=[A._mat('Visor gasket',(.018,.014,.012),.12,.45),
         A._mat('Brushed titanium',(.43,.37,.3),.84,.285),
         A._mat('Alloy seat',(.48,.43,.36),.47,.395)]
    profile=[(.982,-.005,0),(.995,.001,0),(1.008,.003,0),(1.031,.004,0),(1.042,.003,1),
             (1.051,.007,1),(1.065,.009,1),(1.09,.009,1),(1.108,.006,1),(1.118,.004,0),
             (1.126,.003,2),(1.143,.005,2),(1.168,.005,2),(1.201,.002,2),(1.216,-.003,2)]
    verts,faces,ids=[],[],[]
    n=256
    for k,(r,lift,i) in enumerate(profile):
        for j in range(n):
            a=j*2*pi/n
            y,z=ry*r*cos(a),rz*r*sin(a)
            x=x_gold(y,z)
            x+=(x_shell(y,z)-x)*ease(1.,1.16,r)
            verts.append((x+lift,y,z+.018))
            if k:
                u=(k-1)*n+j
                v=(k-1)*n+(j+1)%n
                faces.append((u,u+n,v+n,v))
                ids.append(i)
    data=bpy.data.meshes.new('Visor trim')
    data.from_pydata(verts,[],faces)
    for m in mat:data.materials.append(m)
    for face,i in zip(data.polygons,ids):
        face.material_index=i
        face.use_smooth=True
    trim=bpy.data.objects.new('Visor trim',data)
    trim.parent=shell
    s.collection.objects.link(trim)
    lunar.add(trim)
    trim.shape_key_add(name='Seat')
    inset=trim.shape_key_add(name='Recessed')
    for p in inset.data:p.co.x-=.037
    keys(inset,'value',[(1,1.),(10,0.)])

def gold():
    trim()
    # 球面の同じ局所座標へ光源を投影し、接近時だけ環境の映り込みを限定する。
    t=visor.active_material.node_tree
    out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL')
    shader=out.inputs[0].links[0].from_socket
    pos=t.nodes.new('ShaderNodeTexCoord').outputs['Object']
    Vn=partial(vector_node,t)
    mn=partial(math_node,t)
    # 月面の太陽と視線の二等分線から、楕円体上の反射位置を得る。
    h=V((.9315,.1101,.3466)).normalized()
    dot=Vn('DOT_PRODUCT',Vn('NORMALIZE',pos,(0.,0.,0.)),h)
    low=map_texture(t,dot,.885,1.)
    bs=shader.node
    keys(bs.inputs['Base Color'],'default_value',[(1,(.87,.39,.063,1)),(22,(.87,.39,.063,1)),(38,(.354,.122,.018,1)),(49,(.354,.122,.018,1)),(61,(.87,.39,.063,1))])
    keys(bs.inputs['Roughness'],'default_value',[(1,.127),(22,.127),(37,.088),(50,.088),(63,.127)])
    noise=t.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=180.
    noise.inputs['Detail'].default_value=3.
    t.links.new(Vn('MULTIPLY',pos,(1.,.43,3.2)),noise.inputs['Vector'])
    bump=t.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=.00005
    keys(bump.inputs['Strength'],'default_value',[(1,0.),(19,0.),(32,.18),(51,.18),(64,0.)])
    t.links.new(noise.outputs[0],bump.inputs['Height'])
    t.links.new(bump.outputs[0],bs.inputs['Normal'])
    light=ramp_texture(t,low,[(0.,(.028,.009,.003)),(.56,(.127,.032,.004)),(.88,(.42,.135,.011)),(1.,(1.6,.56,.079))])
    hot=mn('POWER',map_texture(t,dot,.9964,1.,'LINEAR'),5.)
    glow=Vn('ADD',light,Vn('SCALE',(12.,5.3,1.15),hot))
    rim=mn('POWER',map_texture(t,Vn('DOT_PRODUCT',pos,(.801,-.565,.196)),.965,.996),10.)
    em=t.nodes.new('ShaderNodeEmission')
    t.links.new(Vn('ADD',glow,Vn('SCALE',(.024,.059,.089),rim)),em.inputs[0])
    blend=t.nodes.new('ShaderNodeMixShader')
    keys(blend.inputs[0],'default_value',[(1,0.),(23,0.),(38,.285),(44,1.),(53,1.),(60,.17),(75,.08),(95,0.)])
    t.links.new(shader,blend.inputs[1])
    t.links.new(em.outputs[0],blend.inputs[2])
    t.links.new(blend.outputs[0],out.inputs[0])

def jets():
    for i,bell in enumerate(ship.parts['p3_14_bell_x3']):
        p=A._pts(bell)
        mouth=p[p[:,1]<-17.94]
        base=V(((mouth[:,0].min()+mouth[:,0].max())/2,-17.82,(mouth[:,2].min()+mouth[:,2].max())/2))
        print('MOUTH',i,base,len(mouth))
        for j,(radius,length,color,energy) in enumerate(((.54,13,(.22,.37,1),.82),(.17,10,(.47,.67,1),4.8),(.244,1.23,(1.,.37,.071),18.),(.83,1.91,(1.,.39,.069),1.03))):
            data=bpy.data.meshes.new('Ion jet')
            bm=bmesh.new()
            bmesh.ops.create_cone(bm,cap_ends=False,segments=52,radius1=radius,radius2=radius*.36,depth=length)
            bm.to_mesh(data)
            bm.free()
            for face in data.polygons:face.use_smooth=True
            o=local_object(f'Ion jet {i}-{j}',data,base-Y*length*.5)
            o.rotation_euler.x=pi/2
            mat,t,bs=pbr(o.name)
            data.materials.append(mat)
            out=t.nodes.get('Material Output')
            tr=t.nodes.new('ShaderNodeBsdfTransparent')
            em=t.nodes.new('ShaderNodeEmission')
            em.inputs[0].default_value=(*color,1)
            em.inputs[1].default_value=energy
            tex=t.nodes.new('ShaderNodeTexCoord')
            sep=t.nodes.new('ShaderNodeSeparateXYZ')
            t.links.new(tex.outputs['Generated'],sep.inputs[0])
            fade=map_texture(t,sep.outputs[2],.99,0)
            mix=t.nodes.new('ShaderNodeMixShader')
            # 外縁から軸と、先端からベルの奥への二方向の連続な減衰。
            g=t.nodes.new('ShaderNodeNewGeometry')
            v=vector_node(t,'DOT_PRODUCT',g.outputs['Normal'],g.outputs['Incoming'])
            facing=math_node(t,'ABSOLUTE',v,0.)
            radial=math_node(t,'POWER',facing,4.5 if j in (0,3) else 1.7)
            gain=math_node(t,'MULTIPLY',fade,radial)
            t.links.new(math_node(t,'MULTIPLY',gain,[.29,.61,.92,.63][j]),mix.inputs[0])
            t.links.new(tr.outputs[0],mix.inputs[1])
            t.links.new(em.outputs[0],mix.inputs[2])
            t.links.new(mix.outputs[0],out.inputs[0])
            mat.surface_render_method='BLENDED'
            o.visible_shadow=False

def space():
    sky=list(s.world.node_tree.nodes.get('Background').inputs['Color'].default_value)
    first.build_world(s)
    t=s.world.node_tree
    bg=next(n for n in t.nodes if n.type=='BACKGROUND')
    src=bg.inputs[0].links[0].from_socket
    mix=t.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value=sky
    keys(mix.inputs[0],'default_value',[(1,0.),(48,0.),(49,1.)])
    t.links.new(src,mix.inputs[2])
    t.links.new(mix.outputs[0],bg.inputs[0])
    v=next(n for n in t.nodes if n.type=='VECT_MATH' and n.operation=='NORMALIZE')
    links=[l.to_socket for l in v.outputs[0].links]
    rot=t.nodes.new('ShaderNodeVectorRotate')
    rot.rotation_type='EULER_XYZ'
    rot.inputs['Rotation'].default_value=cosmos.to_quaternion().inverted().to_euler()
    t.links.new(v.outputs[0],rot.inputs[0])
    for input_socket in links:t.links.new(rot.outputs[0],input_socket)
    sun,_=first.sun_dirs()
    planets,mars=first.build_mars(s,sun)
    update()
    for o in planets.objects:o.matrix_world=cosmos@o.matrix_world
    update()
    first.mk_light(s,'Sun_Mars','SUN',(1,.96,.9),5.3,direction=cosmos.to_3x3()@V(sun),link=planets)
    for n,col,power,direction in [('Sun_Ship',(1,.78,.53),4.4,(.63,.41,.8)),('Rim_ship',(1,.64,.35),2.1,(-.65,-.64,.24))]:
        first.mk_light(s,n,'SUN',col,power,direction=G.to_3x3()@V(direction),link=ship.collection)
    for o in [shell,visor,*shell.children_recursive]:
        if not ship.collection.objects.get(o.name):ship.collection.objects.link(o)
    for name,col,d,energy in [('Mars bounce',(1,.36,.1),(.24,.97,.12),3.9e5),('Cold fill',(.38,.53,1),(.41,-1,.2),1.7e5)]:
        light=first.mk_light(s,name,'AREA',col,energy,size=130,link=ship.collection)
        light.data.shape='DISK'
        light.data.specular_factor=.14
        keys(light.data,'energy',[(49,0.),(77,0.),(101,energy)])
        light.parent=ship.root
        light.location=V(d)*180/scale
        light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler()
    for o in set(objects)-lunar:
        if o.type in ('MESH','LIGHT'):switch(o,49,True)
    for o in first.build_title(s,cam):
        switch(o,193,True)
        o.visible_glossy=False
    for f in range(245,265):key(s.view_settings,'exposure',f,-24*ease(245,264,f)**2)

def curve(points,f):
    table=np.array(points,dtype=float)
    x=table[:,0]
    y=table[:,1:]
    slope=np.diff(y,axis=0)/np.diff(x)[:,None]
    v=np.zeros_like(y)
    for j,(a,b) in enumerate(zip(slope,slope[1:]),1):
        v[j]=np.divide(2*a*b,a+b,where=a*b>0,out=np.zeros_like(a))
    i=min(len(x)-2,max(0,np.searchsorted(x,f)-1))
    h=x[i+1]-x[i]
    t=max(0,min(1,(f-x[i])/h))
    return (y[i]*(1+2*t)+h*v[i]*t)*(1-t)**2+(y[i+1]*(3-2*t)-h*v[i+1]*(1-t))*t*t

def view(forward,up,roll=0):
    fw=forward.normalized()
    side=fw.cross(up).normalized()
    return M((side,side.cross(fw),-fw)).to_quaternion().inverted()@Q(Z,radians(roll))

def mars_frame(f,lens,drift):
    sx,sy,mx,my,d=curve([(138,.47,.55,1.59,.14,42),(156,.348,.632,1.077,.335,64),
                         (174,.23,.73,.75,.47,139),(210,.205,.809,.5,.5,332),
                         (228,.21,.83,.5,.5,482),(264,.229,.813,.5,.5,563)],f)
    center=V(P.MARS_DIR)*(70000.-drift)
    p=V((0,0,0))
    for _ in range(3):
        aim=P.aim_for_screen(np.array((center-p).normalized()),lens,mx,my)
        p=-V(P.dir_from_screen(aim,lens,sx,sy))*d
    return anchor.inverted()@p,anchor.inverted().to_quaternion()@view(V(aim),Z)

def shoot():
    s.frame_set(1)
    old=arrival.to_quaternion()
    shell.rotation_mode='QUATERNION'
    ship.root.rotation_mode='QUATERNION'
    initial=arrival.translation
    front=L@V((.236,0,.018))
    axis=L.to_3x3()@X
    d0=(initial-front).length
    origin=(initial-front).normalized()
    up=L.to_3x3()@Z
    camR=G.to_quaternion()
    ref=arrival.to_quaternion()
    start_focus=initial+ref@V((0,0,-d0))
    min_dist=999
    samples=[]
    for f in range(2,265):
        clip=curve([(1,.015),(58,.015),(70,.076),(112,.13),(155,.3)],f)[0]
        lens,roll=curve([(1,35,0),(24,49,-.53),(38,59,-.31),(48,78,0),(58,58,-.65),(68,46,-1.9),(84,42,-2),(102,37,-5.3),(116,38,.7),(138,37,1.5),(174,45,0),(194,P.focal(194),0)],f)
        if f>=194:lens=P.focal(f)
        drift=max(0,f-49)**2*.00068
        if f<=48:
            u=ease(1,46,f)
            d=exp(curve([(1,log(d0)),(24,log(1.31)),(38,log(.427)),(48,log(.166))],f)[0])
            pos=front+origin.lerp(axis,u).normalized()*d
            target=front+(start_focus-front)*(1-ease(1,32,f))-up*.0095*ease(16,38,f)*(1-ease(38,47,f))
            q=view(target-pos,Z.lerp(up,u),roll)
        else:
            T=G@M.Translation(Y*drift)
            key(ship.root,'location',f,T.translation)
            key(ship.root,'rotation_quaternion',f,camR)
            m=T@B[min(126,f)]
            key(shell,'location',f,m.translation)
            h=m.to_quaternion()
            h.make_compatible(shell.rotation_quaternion)
            key(shell,'rotation_quaternion',f,h)
            near=B[49]@V((.236,0,.018))
            heading=(W-near).normalized()
            d=exp(curve([(48,log(.166)),(53,log(.211)),(58,log(.364)),(63,log(1.032)),(68,log(2.71)),(84,log(5.18)),(102,log(11.96)),(116,log(23.8)),(138,log(44.0)),(156,log(77)),(174,log(139))],f)[0])
            az,el=curve([(48,14,13),(59,14,13),(68,2,14),(84,-1,16),(102,-9,23),(116,-31,21),(138,-44,22),(156,-51,18)],f)
            a,e=radians(az),radians(el)
            offset=V((cos(a)*cos(e),sin(a)*cos(e),sin(e)))
            focus=W.lerp(V((.2,14.55,.54)),1-ease(49,67,f))
            focus=focus.lerp(V((.59,12.87,.03)),ease(73,102,f))
            focus=focus.lerp(V((0,0,-.36)),ease(99,132,f))
            p=near+offset*d
            p=p.lerp(focus+offset*d,ease(72,120,f))
            target=near.lerp(focus,ease(61,73,f))
            rot=view(target-p,Z,roll)
            if f>=138:
                fp,fq=mars_frame(f,lens,drift)
                k=ease(138,173,f)
                p=p.lerp(fp,k)
                rot=rot.slerp(fq,k)
            pos=T@p
            q=camR@rot
            if f<=105:
                dist=hull.find_nearest(p)[3]
                min_dist=min(dist,min_dist)
                if f<=75:samples.append((f,round(dist,4),list(p)))
        q.make_compatible(old)
        old=q.copy()
        key(cam,'location',f,pos)
        key(cam,'rotation_quaternion',f,q)
        key(cam.data,'lens',f,lens)
        key(cam.data,'clip_start',f,clip)
        key(cam.data,'clip_end',f,25000. if f<=48 else 400000.)
    report['window_path']=samples
    report['lens_to_hull_m']=min_dist
    print('Min hull',min_dist,flush=True)

def audit():
    report['entry']={}
    for f,ref in [(0,prior['previous']),(1,prior)]:
        s.frame_set(f)
        errors={k:float(np.abs(np.array(o.matrix_world)-np.asarray(world)).max()) for k,o,world in [('camera',cam,ref['camera_world']),('visor',visor,ref['visor']['world'])]}
        errors['exposure']=s.view_settings.exposure
        errors['sun_energy']=objects['Lunar noon'].data.energy
        print('ENTRY',f,errors,flush=True)
        report['entry'][f]=errors
    report['rays']={}
    report['opening']={}
    for f in (64,68,84,95,102):
        s.frame_set(f)
        W2=win.matrix_world.translation
        origin=cam.matrix_world.translation
        ray=visor.matrix_world.translation-origin
        ref=objects['AUR_glass_aft_flank_1'].parent.matrix_world
        T=M.Scale(scale,4)@ref.inverted()
        p=T@origin
        v=T.to_3x3()@ray
        k=hull.ray_cast(p,v.normalized(),v.length)[0]
        report['opening'][f]='clear' if k is None else list(k)
    print('OPENING',report['opening'],flush=True)
    for f in [38,*range(43,54),55,59,61,64,68]:
        s.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        matrix=cam.matrix_world
        count={}
        for x in np.linspace(-1.,1.,13):
            for y in np.linspace(-1.,1.,9):
                v=matrix.to_3x3()@V((18*x,10.125*y,-cam.data.lens))
                hit=s.ray_cast(dg,matrix.translation,v.normalized(),distance=20.)
                name=hit[4].name if hit[0] else 'sky'
                count[name]=count.get(name,0)+1
        print('RAY',f,count,flush=True)
        report['rays'][f]=count
    s.frame_set(228)
    print('MARS',objects['Mars'].matrix_world.translation)
    (D/'assembly.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))

inherit()
pilot()
gold()
jets()
space()
shoot()
audit()
s.frame_set(1)
bpy.data.orphans_purge(do_recursive=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'motion_iter_2.blend'),compress=True)
