"""乾いた胡桃材の天板。細い導管は法線、深い刃跡は楔形の実際の切り欠き。"""
from pathlib import Path
from math import hypot
import bpy
import craft
from basis04 import read,sha
from materials import material
ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene04'
assert sha(Path(craft.__file__))=='f91fc92b2a365e4d200682f606d1c41963cdd860e387686ed4e5e20ec1d021cb'

def cuts(top):
    vertices=[]
    faces=[]
    for x,y,u,v,w in read(ROOT/'marks.json'):
        if w<.00106:continue
        h=hypot(u-x,v-y)
        dx,dy=w*(v-y)/h,w*(x-u)/h
        k=len(vertices)
        for a,b in ((x,y),(u,v)):
            vertices.extend([(a+.43+dx,b-.62,.02845),(a+.43-dx,b-.62,.02845),(a+.43,b-.62,.02757)])
        faces.extend(tuple(k+j for j in face)for face in [(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)])
    mesh=bpy.data.meshes.new('Chisel paths')
    mesh.from_pydata(vertices,[],faces)
    tool=bpy.data.objects.new('Engraving tool',mesh)
    top.users_collection[0].objects.link(tool)
    tool.parent=top.parent
    tool.location=top.location
    tool.hide_render=True
    cut=top.modifiers.new('Cuts to 0.43 mm','BOOLEAN')
    cut.operation='DIFFERENCE'
    cut.object=tool
    cut.solver='EXACT'
    cut.use_self=True
    return len(vertices)//6

def wood(top):
    m,s,out=material('French walnut • six plain-sawn boards')
    tex=s.node('TexCoord').outputs['Generated']
    im=bpy.data.images.load(str(ROOT/'walnut.png'))
    im.colorspace_settings.name='Non-Color'
    data=s.node('TexImage',tex,image=im,extension='EXTEND').outputs[0]
    x,y,z=s.node('SeparateXYZ',tex).outputs[:3]
    depth=s.calc('SUBTRACT',1.,z)
    end_distance=s.calc('MINIMUM',x,s.calc('SUBTRACT',1.,x))
    # 長辺は上端から下端に向かって、XZ面へ木取りを折り返す。
    front=s.range(y,.33,.67,.043,-.043)
    fold=s.add(y,s.mul(depth,front))
    lateral=s.node('CombineXYZ',x,fold,0.).outputs[0]
    long_face=s.node('TexImage',lateral,image=im,extension='EXTEND').outputs[0]
    # 短辺のYZ断面。年輪の中心は上端の外側。繊維の走りを切る面で色を暗くする。
    board=s.calc('FRACT',s.mul(6.,y))
    center=s.mul(.207,s.add(board,-.47))
    h=s.add(.031,s.mul(.056,depth))
    radius=s.calc('SQRT',s.add(s.mul(center,center),s.mul(h,h)))
    rings=s.calc('SINE',s.add(s.mul(radius,1330.),s.mul(3.1,s.noise(tex,12.,2))))
    end=s.node('CombineXYZ',s.add(.353,s.mul(.117,rings)),.608,s.add(.54,s.mul(.09,rings))).outputs[0]
    side=s.mix(s.range(end_distance,.0001,.0038,1.,0.),long_face,end)
    # 値と一次微分が連続する面取り。平面中央の木目は前のテイクと同じ。
    data=s.mix(s.range(depth,.002,.138),data,side)
    tint,rough,height=s.node('SeparateColor',data).outputs[:3]
    late=s.mix(tint,(.019,.005,.0015),(.172,.048,.011))
    base=s.mix(tint,late,s.mix(tint,(.063,.013,.002),(.30,.129,.043)))
    bump=s.node('Bump')
    s.set(bump,Strength=.69,Distance=.00048,Height=height)
    p=s.node('BsdfPrincipled')
    s.set(p,Base_Color=base,Normal=bump.outputs[0],Roughness=rough,IOR=1.465,Specular_IOR_Level=.29,
          Coat_Weight=.068,Coat_Roughness=s.add(rough,-.106),Coat_Normal=bump.outputs[0])
    s.out(out,'Surface',p.outputs[0])
    top.active_material=m
    top.modifiers[0].segments=5
    return cuts(top)

def dress(shot):
    sc=shot.sc
    count=wood(sc.objects['WS_Desk_Top'])
    varied=set()
    for root in sorted(shot.study.room.children,key=lambda o:o.name):
        if not root.name.startswith(('WS_Shelf','WS_Desk_Books','WS_LeftBooks','WS_Compass','WS_Tripo_Mug','WS_Forma_Compass')):continue
        for ob in [root,*root.children_recursive]:
            if ob.type!='MESH':continue
            for mat in ob.data.materials:
                if mat and mat not in varied and mat.node_tree and craft.principled(mat):
                    craft.vary(mat,hue=.009,value=.24,rough=.17,scale=12,seed=13)
                    varied.add(mat)
    print('VERIFIED walnut cuts, prop materials',count,len(varied),flush=True)
    porcelain(sc)
    plaques(shot)

def plaques(shot):
    """三つの展示台に打った古い真鍮の名札と鋲。"""
    import bmesh
    brass,s,out=material('Brushed brass')
    p=s.node('BsdfPrincipled')
    s.set(p,Metallic=.71,Base_Color=(.326,.149,.037),Roughness=.412)
    s.out(out,'Surface',p.outputs[0])
    craft.vary(brass,value=.23,scale=91)
    black,s,out=material('Burnished pin')
    p=s.node('BsdfPrincipled')
    s.set(p,Metallic=.52,Base_Color=(.052,.026,.017),Roughness=.361)
    s.out(out,'Surface',p.outputs[0])
    def shape(data,mat,loc):
        ob=bpy.data.objects.new('Display',data)
        shot.study.set.objects.link(ob)
        ob.parent=shot.study.room
        ob.location=loc
        data.materials.append(mat)
        return ob
    for y,label in [(.88,'V-2'),(1.08,'REDSTONE'),(1.32,'SATURN V')]:
        for offset in (0,-.048,.048):
            mesh=bpy.data.meshes.new('Label' if not offset else 'Stud')
            bm=bmesh.new()
            if offset:bmesh.ops.create_uvsphere(bm,u_segments=12,v_segments=8,radius=.0023)
            else:
                bmesh.ops.create_cube(bm,size=1.)
                bmesh.ops.scale(bm,vec=(.002,.107,.023),verts=bm.verts[:])
            bm.to_mesh(mesh)
            bm.free()
            obj=shape(mesh,black if offset else brass,(-.9288 if not offset else -.9277,y+offset,1.24))
            if not offset:craft.bevel(obj,width=.00084,segments=3)
        font=bpy.data.curves.new('Stamped letters','FONT')
        font.body=label
        font.align_x='CENTER'
        font.align_y='CENTER'
        font.size=.014
        font.extrude=.00013
        ob=shape(font,black,(-.92774,y,1.24))
        ob.rotation_euler=(1.57079633,0.,1.57079633)

def porcelain(sc):
    import bmesh
    mug=next(o for o in sc.objects['WS_Tripo_Mug4K'].children_recursive if o.type=='MESH')
    mesh=mug.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-6)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    for e in bm.edges:e.smooth=True
    bm.to_mesh(mesh)
    bm.free()
    for name in ('custom_normal','sharp_edge'):
        attr=mesh.attributes.get(name)
        if attr:mesh.attributes.remove(attr)
    mesh.shade_smooth()
    subdiv=mug.modifiers.new('Thrown ceramic','SUBSURF')
    subdiv.levels=subdiv.render_levels=2
    p=craft.principled(mug.active_material)
    if p:
        s=craft._source(mug.active_material.node_tree,p.inputs['Roughness'],'VALUE')
        tree=mug.active_material.node_tree
        tree.links.new(craft._math(tree,'MULTIPLY',s,.74),p.inputs['Roughness'])
        p.inputs['Coat Weight'].default_value=.24
        p.inputs['Coat Roughness'].default_value=.21
    print('VERIFIED ceramic',len(mesh.vertices),mesh.has_custom_normals,flush=True)

def finish_cup(shot,control=False):
    """細分だけを外す対照。次に胴と口縁を元の回転断面から再構成し把手を残す。"""
    import bmesh
    import math
    from mathutils import Vector,Matrix
    sc=shot.sc
    mug=next(o for o in sc.objects['WS_Tripo_Mug4K'].children_recursive if o.type=='MESH')
    if control:
        mug.modifiers['Thrown ceramic'].show_render=False
        return
    if getattr(shot,'rim',False):return
    shot.rim=True
    mug.modifiers['Thrown ceramic'].show_render=True
    bm=bmesh.new()
    bm.from_mesh(mug.data)
    bm.verts.ensure_lookup_table()
    # 支給メッシュは本体288点、取手は別の連結成分。元データでの高さは102mm。
    high=max(range(3),key=lambda i:max(v.co[i]for v in bm.verts)-min(v.co[i]for v in bm.verts) if i!=0 else 0.)
    orientation=Matrix.Identity(3) if high==2 else Matrix.Rotation(-math.pi/2,3,'X')
    seed=max(bm.verts,key=lambda v:v.co[high])
    barrel={seed}
    stack=[seed]
    while stack:
        v=stack.pop()
        for e in v.link_edges:
            j=e.other_vert(v)
            if j in barrel:continue
            barrel.add(j)
            stack.append(j)
    print('VERIFIED cup topology',len(barrel),len(bm.verts),high,tuple(seed.co),flush=True)
    assert len(barrel)==288
    bottom=min(v.co[high]for v in barrel)
    extent=(seed.co[high]-bottom)/.102
    center=Vector([(min(v.co[i]for v in barrel)+max(v.co[i]for v in barrel))*.5 for i in range(3)])
    center[high]=bottom
    bmesh.ops.delete(bm,geom=list(barrel),context='VERTS')
    bm.to_mesh(mug.data)
    bm.free()
    # 直立した胴に接する半径1.4mmの丸みと内壁支持ループ。高さと面法線を一周そろえる。
    profile=[(.022,0.),(.04,0.),(.04153,.00031),(.04283,.00117),(.04369,.00247),
             (.044,.004),(.044,.009),(.044,.092),(.044,.0995)]
    for i in range(9):
        a=math.pi*i/16
        profile.append((.0426+.0014*math.cos(a),.1006+.0014*math.sin(a)))
    for i in range(9):
        a=math.pi*(.5+i/16)
        profile.append((.0399+.0014*math.cos(a),.1006+.0014*math.sin(a)))
    profile.extend([(.0385,.0995),(.0385,.092),(.0385,.0095),(.03747,.00667),(.035,.0055),(.022,.0055)])
    count=144
    pos=[orientation@Vector((r*math.cos(i*math.tau/count),r*math.sin(i*math.tau/count),z))
         for r,z in profile for i in range(count)]
    faces=[]
    for j in range(len(profile)-1):
        for i in range(count):
            a=j*count+i
            b=j*count+(i+1)%count
            faces.append((a,b,b+count,a+count))
    faces.extend([tuple(reversed(range(count))),tuple(range(len(pos)-count,len(pos)))])
    shell=bpy.data.meshes.new('Turned cup')
    shell.from_pydata(pos,[],faces)
    shell.materials.append(mug.active_material)
    shell.shade_smooth()
    body=bpy.data.objects.new('Porcelain • lip 5.5 mm',shell)
    shot.study.props.objects.link(body)
    body.parent=mug
    body.location=center
    body.scale=(extent,)*3
    coffee=sc.objects['WS_Mug_Coffee']
    # コーヒーを取っ手込みのバウンディングボックス中心から容器の軸心へ戻す。
    coffee.parent=body
    coffee.matrix_parent_inverse=Matrix.Identity(4)
    coffee.location=orientation@Vector((0.,0.,.092))
    coffee.rotation_mode='QUATERNION'
    coffee.rotation_quaternion=orientation.to_quaternion()
    coffee.scale=(1.073,1.073,1.)
    print('VERIFIED turned rim',len(profile),count,flush=True)
