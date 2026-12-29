"""Tripo支給の笠の実内壁と外壁、電球と金具を分ける。"""
from math import cos,sin,radians,tau
import bpy,numpy as np
from mathutils import Vector
from basis04 import dump
from frame04 import LOCATION,ROTATION
from desk_check import coords,faces
from glassmap import classify,local
from materials import material
from workshop import space

def spun():
    brass,s,out=material('Brass • hand rubbed')
    uv=s.node('TexCoord').outputs['Generated']
    age=s.noise(uv,5.,3,.56)
    fleck=s.noise(uv,117.,2,.48)
    grain=s.node('Bump')
    s.set(grain,Height=fleck,Distance=.000012,Strength=.074)
    p=s.node('BsdfPrincipled')
    # 長く触った稜線を磨き、溝にだけ茶色い酸化膜を残す。
    ridge=s.node('Attribute',attribute_name='Ridge polish').outputs['Fac']
    colour=s.mix(s.range(age,.19,.84),(.225,.101,.035),(.317,.153,.053))
    color=s.mix(ridge,colour,(.529,.306,.113))
    rough=s.add(s.range(fleck,.18,.85,.336,.397),s.mul(-.118,ridge))
    s.set(p,Base_Color=color,Metallic=.892,Roughness=rough,
          Coat_Weight=.059,Coat_Roughness=.264,Normal=grain.outputs[0])
    s.out(out,'Surface',p.outputs[0])
    return brass

def lightbox():
    opal,s,out=material('Ceramic diffuser • central bulb')
    p=s.node('BsdfPrincipled')
    s.set(p,Base_Color=(.781,.571,.315),Emission_Color=(1.,.569,.215),Emission_Strength=1.36,
          Transmission_Weight=.42,Roughness=.331,IOR=1.48)
    s.out(out,'Surface',p.outputs[0])
    return opal

def shade(name):
    m,s,out=material('Rolled emerald • double wall')
    p=s.node('BsdfPrincipled')
    uv=s.node('TexCoord').outputs['Generated']
    waviness=s.noise(uv,10.,3,.54)
    grain=s.noise(uv,107.,2,.55)
    bump=s.node('Bump')
    s.set(bump,Height=s.add(waviness,s.mul(.019,grain)),Distance=.000417,Strength=.36)
    roll=s.node('Attribute',attribute_name='Rolled edge').outputs['Fac']
    s.set(p,Base_Color=(.821,.986,.913),IOR=1.517,Transmission_Weight=1.,
          Emission_Color=(.027,.234,.076),Emission_Strength=s.mul(.463,roll),
          Roughness=s.range(waviness,.18,.79,.063,.136),Normal=bump.outputs[0])
    # 笠内側の白い被せ層。電球と開口からの近さで面輝度を変える。
    pos=s.node('NewGeometry').outputs['Position']
    lamp=space((-.718,.62,1.077))
    dist=s.vec('DISTANCE',pos,lamp)
    prox=s.range(dist,.079,.157,1.,.0)
    level=s.range(s.node('SeparateXYZ',pos).outputs[2],lamp.z-.022,lamp.z+.092,1.,0.)
    warm=s.mix(level,(.648,.789,.761),(1.,.596,.362))
    opal=s.node('BsdfPrincipled')
    amount=s.add(.069,s.add(s.mul(.137,prox),s.mul(.515,s.mul(level,level))))
    s.set(opal,Base_Color=(.645,.582,.446),Emission_Color=warm,Emission_Strength=amount,
          Transmission_Weight=.212,IOR=1.47,Roughness=.394)
    amount.node.label='Milk emission'
    m.cycles.emission_sampling='NONE'
    inner=s.node('Attribute',attribute_name=name).outputs['Fac']
    inner=s.range(inner,.16,.785)
    # 巻いた端は研磨面よりも曇り、白い強い反射を避ける。
    edge=s.range(roll,.018,.52)
    s.set(p,Roughness=s.add(s.range(waviness,.18,.79,.063,.136),s.mul(.212,edge)),
          Specular_IOR_Level=s.range(edge,0.,1.,.5,.326),
          Base_Color=s.mix(edge,(.821,.986,.913),(.232,.805,.428)),
          Transmission_Weight=s.range(edge,.0,1.,1.,.74))

    s.out(out,'Surface',s.node('MixShader',inner,p.outputs[0],opal.outputs[0]).outputs[0])
    # 密度は1/m。光がガラス内を進んだ距離によって緑成分が残る。
    absorption=s.node('VolumeAbsorption')
    s.set(absorption,Color=(.042,.813,.443),Density=852.)
    s.out(out,'Volume',absorption.outputs[0])
    return m

def repair_interior(bm,ob):
    """被せガラスの内側で裏返った面を含む、三角形三枚の扇だけを張り直す。"""
    import bmesh
    bm.normal_update()
    liner=bm.verts.layers.float.get('Milk glass')
    scale=ob.matrix_world.to_3x3()
    repairs=[]
    candidates=[]
    for v in bm.verts:
        if len(v.link_edges)!=3 or len(v.link_faces)!=3:continue
        faces0=list(v.link_faces)
        if not all(f.material_index==1 and len(f.verts)==3 for f in faces0):continue
        if min(a.normal.dot(b.normal) for a in faces0 for b in faces0)>-.86:continue
        areas=[]
        for patch in faces0:
            a,b,c=[u.co for u in patch.verts]
            areas.append(.5e6*(scale@(b-a)).cross(scale@(c-a)).length)
        if min(areas)>.02 or max(areas)<.65:continue
        ring=[e.other_vert(v)for e in v.link_edges]
        values=[u[liner]for u in ring]
        print('CHECK LAMP liner',v.index,areas,values,flush=True)
        if sum(values)<1.6:continue
        candidates.append((v,ring,areas))
    for v,ring,areas in candidates:
        # 光源の形、外面の厚さ、開口、両端の真鍮の輪郭は変えない。
        bmesh.ops.dissolve_verts(bm,verts=[v],use_face_split=False,use_boundary_tear=False)
        fan=next(f for f in ring[0].link_faces if set(f.verts)==set(ring))
        fan.material_index=1
        fan.smooth=True
        for u in ring:u[liner]=1.
        repairs.append(dict(source_area_mm2=areas,adjacent=[len(u.link_faces)for u in ring]))
    bm.normal_update()
    return repairs


def repair_slivers(bm,ob):
    """fit29で3隣接面すべてに対し反転していた内壁の微小面だけを修復。
    最長辺を固定し、その対頂点の高さを周囲の向きに0.026mm確保する。
    """
    liner=bm.verts.layers.float.get('Milk glass')
    scale=ob.matrix_world.to_3x3()
    # 同じ支給メッシュのfit29で確認した頂点の三つ組に限定。原型の局所空間では
    # 高さ数µmの面法線が丸めで逆向きにもなり得るため、再選別には使わない。
    ids={(20855,20864,20865),(33040,33045,33047),(8133,10271,10273),(11620,11623,11625)}
    bm.verts.index_update()
    records=[]
    for face in bm.faces:
        if tuple(sorted(v.index for v in face.verts))not in ids:continue
        if face.material_index!=1 or len(face.verts)!=3:continue
        if sum(v[liner]for v in face.verts)<=1.5:continue
        a,b,c=[v.co for v in face.verts]
        area=.5e6*(scale@(b-a)).cross(scale@(c-a)).length
        if area>.025:continue
        others=[other for edge in face.edges for other in edge.link_faces if other!=face]
        assert len(others)==3
        pts=list(face.verts)
        i=max(range(3),key=lambda j:(pts[j-1].co-pts[(j+1)%3].co).length)
        v=pts[i]
        start=pts[i-1].co
        axis=(pts[(i+1)%3].co-start).normalized()
        heel=start+axis*(v.co-start).dot(axis)
        normal=sum((f.normal for f in others),Vector((0.,0.,0.))).normalized()
        direction=axis.cross(normal).normalized()
        new=heel+direction*(.000026/(scale@direction).length)
        shift=1000.*(scale@(new-v.co)).length
        assert shift<.035,shift
        records.append(dict(vertex=v.index,before_mm2=area,shift_mm=shift))
        v.co=new
    bm.normal_update()
    print('VERIFIED liner slivers',records,flush=True)
    assert len(records)==4
    return records


def install(shot,folder):
    sc=shot.sc
    ob=next(o for o in sc.objects['WS_Bankers_Lamp'].children_recursive if o.type=='MESH')
    ob.visible_glossy=True
    ob.visible_diffuse=True
    mesh=ob.data
    shot.office.update()
    points=(coords(mesh,ob.matrix_world)-np.array(LOCATION))@np.array(ROTATION.to_matrix())
    tri=faces(mesh)
    glass,liner,diffuser,lip,incidence=classify(points,tri)
    polygons=np.empty(len(tri),'i')
    mesh.loop_triangles.foreach_get('polygon_index',polygons)
    face=np.zeros(len(mesh.polygons),'i')
    face[polygons[glass]]=1
    face[polygons[diffuser]]=2
    # 被せガラスの端は三角形で切らず、上下の壁を頂点ごとに平均して連続にする。
    coat=mesh.attributes.new('Milk glass','FLOAT','POINT')
    weight=np.bincount(tri.ravel(),weights=np.repeat(liner.astype(float),3),minlength=len(points))
    weight/=np.maximum(1,np.bincount(tri.ravel(),minlength=len(points)))
    coat.data.foreach_set('value',weight.astype('f'))
    roll=mesh.attributes.new('Rolled edge','FLOAT','POINT')
    u,v,h=local(points).T
    bound=h-.05650641*u-.08078282*v+4.16974
    val=np.clip((8.-bound)/5.,0.,1.)
    roll.data.foreach_set('value',(val*val*(3.-2.*val)).astype('f'))
    inside=np.zeros(len(mesh.polygons),'f')
    inside[polygons[liner]]=1.
    coat=mesh.attributes['Milk glass']
    mesh.materials.clear()
    for m in [spun(),shade(coat.name),lightbox()]:mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',face)
    mesh.update()
    # トリポ原型内の旧球を取り外し、既存の透明電球とコイルを口金の中心線に合わせる。
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.000001)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==2],context='FACES')
    # 元メッシュの三重辺にぶら下がる孤立三角形を外す。
    tabs=[f for f in bm.faces if sorted(len(e.link_faces) for e in f.edges)==[1,1,3]]
    bmesh.ops.delete(bm,geom=tabs,context='FACES')
    open_edges=[e for e in bm.edges if e.is_boundary]
    if open_edges:
        from collections import Counter
        # 旧口金の切断面をループごとに塞ぎ、法線を隣接面に合わせる。
        remaining=set(open_edges)
        while remaining:
            edge=min(remaining,key=lambda e:e.index)
            remaining.remove(edge)
            ring=[edge.link_loops[0].link_loop_next.vert,edge.link_loops[0].vert]
            while ring[-1]!=ring[0]:
                e=next(e for e in ring[-1].link_edges if e in remaining)
                remaining.remove(e)
                ring.append(e.other_vert(ring[-1]))
            face_new=bm.faces.new(ring[:-1])
            adjacent=[f.material_index for e in face_new.edges for f in e.link_faces if f!=face_new and f.material_index<=1]
            face_new.material_index=Counter(adjacent).most_common(1)[0][0]if adjacent else 0
    # 接合部で切り替わるのは真鍮とガラスだけ。被せ層は同一ガラス内で連続に補間。
    for _ in range(4):
        splits=[v for v in bm.verts if sum(len({f.material_index for f in e.link_faces})>1 for e in v.link_edges)>2]
        if not splits:break
        for v in splits:
            label=int(sum(f.material_index for f in v.link_faces)*2>=len(v.link_faces))
            for f in v.link_faces:f.material_index=label
    flattened=repair_interior(bm,ob)
    slivers=repair_slivers(bm,ob)
    boundaries=[e for e in bm.edges if len(set(f.material_index for f in e.link_faces))>1]
    nodes={v for e in boundaries for v in e.verts}
    branch=sum(sum(1 for e in v.link_edges if len(set(f.material_index for f in e.link_faces))>1)!=2 for v in nodes)
    print('VERIFIED shell closure',len(open_edges),sum(e.is_boundary for e in bm.edges),len(boundaries),branch,flush=True)
    closure=dict(before=len(open_edges),after=sum(e.is_boundary for e in bm.edges),seams=len(boundaries),junctions=branch,
                 liner=flattened,slivers=slivers)
    # 取り外した三角形のループ法線を保持せず、乳白層の曲面を再評価。
    for face0 in bm.faces:
        if face0.material_index==1:
            face0.smooth=True
            for edge0 in face0.edges:
                if all(f.material_index==1 for f in edge0.link_faces):edge0.smooth=True
    bm.to_mesh(mesh)
    bm.free()
    custom=mesh.attributes.get('custom_normal')
    if custom:mesh.attributes.remove(custom)
    # 外壁の薄い三角面が一つだけ異なる反射を返さないよう頂点法線を平滑化。
    mesh.update()
    count=len(mesh.vertices)
    normals=np.empty((count,3),'f')
    mesh.vertices.foreach_get('normal',normals.ravel())
    exterior=np.zeros(count,bool)
    facets=faces(mesh)
    slot=np.array([f.material_index for f in mesh.loop_triangles])
    exterior[facets[slot==1].ravel()]=True
    exterior[facets[slot!=1].ravel()]=False
    exterior&=np.array([v.value for v in mesh.attributes['Milk glass'].data])<.05
    exterior&=np.array([v.value for v in mesh.attributes['Rolled edge'].data])<.1
    i,j=facets.ravel(),np.roll(facets,1,axis=1).ravel()
    valid=exterior[i]&exterior[j]&((normals[i]*normals[j]).sum(1)>.79)
    i,j=i[valid],j[valid]
    for _ in range(3):
        smooth=normals*2.
        np.add.at(smooth,i,normals[j])
        normals=smooth/np.maximum(np.linalg.norm(smooth,axis=1,keepdims=True),1.e-8)
    normals[~exterior]=0.
    mesh.normals_split_custom_set_from_vertices(normals.tolist())
    mesh.materials.pop(index=2)
    mesh.update()
    flange(shot,ob,mesh.materials[0])
    socket(shot,mesh.materials[0])
    if getattr(shot,'instrument',True):
        from compass04 import connect
        connect(shot)
        from ferrule import collar
        collar(shot)
    counts=np.bincount(face)
    assert len(counts)==3 and min(counts)>1000 and liner.sum()>5000
    # 窓の縦桟から来る狭い反射だけを足す。発光面を直接カメラには映さない。
    source=bpy.data.lights.new('Window strip','AREA')
    source.shape='RECTANGLE'
    source.size=.125
    source.size_y=.674
    source.color=(.54,.715,1.)
    source.diffuse_factor=.0
    source.specular_factor=1.
    obj=bpy.data.objects.new(source.name,source)
    shot.study.set.objects.link(obj)
    obj.parent=shot.study.room
    obj.location=(-.097,1.565,1.646)
    obj.rotation_euler=(Vector((-.703,.611,1.096))-obj.location).to_track_quat('-Z','Y').to_euler()
    obj.visible_camera=False
    receivers=bpy.data.collections.new('Glass and brass')
    receivers.objects.link(ob)
    obj.light_linking.receiver_collection=receivers
    shot.study.lamps[obj.name]=(obj,1.913)
    info=dict(closure=closure,brass=int(counts[0]),glass=int(counts[1]),opal=int(inside.sum()),old_bulb_removed=int(counts[2]),
              density=852.,glass_ior=1.517,colour=[.042,.813,.443],window=[source.size,source.size_y])
    dump(folder/'lamp.json',info)
    print('VERIFIED lamp',info,flush=True)


def flange(shot,ob,metal):
    # 元の金具の丸座径を採寸。耳軸を残し、真鍮座金の巻き縁を軸方向に旋削する。
    c,s=cos(radians(38)),sin(radians(38))
    outline=[(-113.5,12.6),(-114.6,14.8),(-114.7,18.6),(-114.2,19.5),
             (-113.35,19.92),(-112.8,20.77),(-112.43,22.),(-111.53,22.73),
             (-110.71,22.96),(-109.69,22.85),(-108.87,22.23),(-107.7,21.94),
             (-105.7,21.7),(-104.8,21.46),(-103.4,21.1),(-101.2,21.6),(-99.5,23.),
             (-98.1,23.4),(-96.3,23.35),(-94.5,22.64),(-93.4,20.85),(-93.3,18.7),
             (-93.3,12.41)]
    n=96
    verts=[]
    polys=[]
    for j,(u,r)in enumerate(outline):
        for i in range(n):
            v=26.+r*cos(i*tau/n)
            h=27.+r*sin(i*tau/n)
            verts.append((-.718+.001*(s*u+c*v),.62+.001*(c*u-s*v),1.057+.001*h))
            a,b=j*n+i,j*n+(i+1)%n
            d,f=(a+n)%(n*len(outline)),(b+n)%(n*len(outline))
            polys.append((a,d,f,b))
    mesh=bpy.data.meshes.new('Brass washer')
    mesh.from_pydata(verts,[],polys)
    mesh.shade_smooth()
    mesh.materials.append(metal)
    ring=bpy.data.objects.new('Pivot • 45.92 mm',mesh)
    shot.study.props.objects.link(ring)
    ring.parent=shot.study.room
    ring.visible_diffuse=True
    ring.visible_glossy=True


def socket(shot,metal):
    c,s=cos(radians(38)),sin(radians(38))
    def local(u,v,h):
        return Vector((-.718+.001*(s*u+c*v),.62+.001*(c*u-s*v),1.057+.001*h))
    center=local(4.,25.,5.)
    base=local(-85.,21.,27.)
    q=(center-base).to_track_quat('Y','Z')
    for obj in shot.study.bulb:
        obj.location=center
        obj.rotation_mode='QUATERNION'
        obj.rotation_quaternion=q
    # 首から口金の筒へ。開口の内径は電球の首部、奥側は支柱の軸径に対応。
    profile=[(-97.,15.),(-96.,19.3),(-95.,20.7),(-92.,20.7),(-87.,19.9),(-85.,19.1),
             (-84.,18.2),(-80.,17.72),(-71.,17.3),(-69.,17.9),(-68.,17.9),(-67.,17.2),
             (-59.,16.8),(-56.,17.4),(-54.,17.6),(-52.,16.7),(-49.,16.7),
             (-47.,17.5),(-44.,17.5),(-43.,16.5),(-43.,12.4),(-43.6,11.45),(-44.5,10.89),(-46.,10.17),(-48.,8.74),(-50.,7.12),(-51.,5.79),(-52.,4.71),(-52.85,3.12),(-53.16,1.12),(-54.,.7),(-61.,12.),(-97.,12.)]
    if getattr(shot,'instrument',True):
        profile=profile[:20]+[(-56.,12.4),(-56.,9.4),(-58.,9.4),(-60.,12.),(-97.,12.)]
    # 丸めは外側に限定。内部の嵌合寸法は従来通り。
    softened=[]
    for j in range(20):
        b=np.array(profile[j])
        if not j:
            softened.append(profile[j])
            continue
        a=b+.24*(np.array(profile[j-1])-b)
        c=b+.24*(np.array(profile[j+1])-b)
        for t in np.linspace(0.,1.,6):
            softened.append(tuple(a*(1-t)**2+2*t*(1-t)*b+c*t*t))
    join=len(softened)-1
    profile=softened+profile[20:]
    n=192
    vertices=[]
    faces=[]
    for j,(y,r) in enumerate(profile):
        for i in range(n):
            v=(r*cos(i*tau/n),y,r*sin(i*tau/n))
            vertices.append(tuple(.001*x for x in v))
            a,b=j*n+i,j*n+(i+1)%n
            d,f=(a+n)%(n*len(profile)),(b+n)%(n*len(profile))
            faces.append((a,d,f,b))
    mesh=bpy.data.meshes.new('Mount')
    mesh.from_pydata(vertices,[],faces)
    mesh.shade_smooth()
    for face in mesh.polygons:
        if face.index//n in (join,join+1,len(profile)-1):face.use_smooth=False
    polish=mesh.attributes.new('Ridge polish','FLOAT','POINT')
    r=np.array([v[1]for v in profile])
    shoulder=np.interp([v[0]for v in profile],[-97,-94,-80,-59,-43],[18.,19.,17.56,16.73,16.71])
    weight=np.clip((r-shoulder+.16)/.99,0.,1.)
    polish.data.foreach_set('value',np.repeat(weight,n).astype('f'))
    mesh.materials.append(metal)
    holder=bpy.data.objects.new('Edison sleeve',mesh)
    shot.study.props.objects.link(holder)
    holder.parent=shot.study.room
    holder.location=center
    holder.rotation_mode='QUATERNION'
    holder.rotation_quaternion=q
