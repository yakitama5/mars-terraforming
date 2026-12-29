"""操縦室の積層ガラス、反射を抑えた窓の外枠、印刷を保護する外板の領域。"""
import numpy as np
import bpy
from materials import material,Shader
from canvas import craft
import fasteners
import brush07

# F179の撮影姿勢で24本の締結具を実ポリゴンへ逆投影（master/rivets.py）。
# 半径は画面で読めた約10.8pxから求めた船体ローカル単位。
STUDS=np.array([
    (0.796271, 15.592970, 1.307914, 0.026351),
    (0.755528, 15.807064, 1.282139, 0.026585),
    (0.706759, 16.047956, 1.253163, 0.026956),
    (0.776020, 16.195890, 1.088565, 0.026773),
    (0.914608, 16.173722, 0.844818, 0.026263),
    (1.050354, 16.153928, 0.594299, 0.025910),
    (1.149219, 15.967441, 0.487317, 0.025493),
    (1.176241, 15.748836, 0.551835, 0.025174),
    (1.201151, 15.520645, 0.617855, 0.024959),
    (1.166862, 15.377334, 0.802329, 0.024883),
    (1.042832, 15.397596, 1.006081, 0.025284),
    (0.932029, 15.420278, 1.191233, 0.025711),
    (0.768503, 16.271816, 1.059359, 0.026906),
    (0.621776, 16.459640, 1.114435, 0.027919),
    (0.588217, 16.718383, 0.960013, 0.028629),
    (0.565679, 16.909224, 0.851726, 0.029206),
    (0.533363, 17.109693, 0.730076, 0.029942),
    (0.606546, 17.236753, 0.583654, 0.030010),
    (0.725924, 17.232120, 0.461396, 0.029544),
    (0.837003, 17.065003, 0.392968, 0.028725),
    (0.946192, 16.741435, 0.396687, 0.027554),
    (1.052317, 16.408357, 0.405119, 0.026519),
    (1.027186, 16.234648, 0.585947, 0.026116),
    (0.894521, 16.254907, 0.823836, 0.026474),
])


def unit(x):
    return x/np.maximum(1.e-10,np.linalg.norm(x,axis=-1,keepdims=True))

def smooth(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)

def matrix(obj,root):
    return np.asarray(root.matrix_world.inverted()@obj.matrix_world)

def local(obj,root):
    p=np.empty((len(obj.data.vertices),3),'f')
    obj.data.vertices.foreach_get('co',p.ravel())
    t=matrix(obj,root)
    return p@t[:3,:3].T+t[:3,3]

def hardware(ship,ob,p,take):
    me=ob.data
    new,weights,heads,positions=fasteners.machinist(p,STUDS)
    import outer07
    new,delta,extra,mounts=outer07.replace(new,STUDS)
    weights=np.maximum(weights,delta)
    m=matrix(ob,ship.root)
    coords=(new-m[:3,3])@np.linalg.inv(m[:3,:3]).T
    me.vertices.foreach_set('co',coords.astype('f').ravel())
    me.update()
    me.calc_loop_triangles()
    tri=np.empty((len(me.loop_triangles),3),'i')
    loops=np.empty_like(tri)
    me.loop_triangles.foreach_get('vertices',tri.ravel())
    me.loop_triangles.foreach_get('loops',loops.ravel())
    def normal(q):
        a,b,c=q[tri].transpose(1,0,2)
        return np.cross(b-a,c-a)
    n=normal(p)
    moved=(weights[tri].max(axis=1)>0.)
    area=((normal(new)*n).sum(1)/np.maximum((n*n).sum(1),1.e-17))[moved]
    assert area.min()>.04,area.min()
    faces,blend,seat,plate=fasteners.highlight(new,tri,STUDS)
    def corners(name,values):
        vector=len(values.shape)==2
        a=me.attributes.new(name,'FLOAT_VECTOR' if vector else 'FLOAT','CORNER')
        data=np.zeros((len(me.loops),3 if vector else 1),'f')
        data[loops]=values.reshape(len(values),1,-1)
        a.data.foreach_set('vector' if vector else 'value',data.ravel())
    corners('Machined face',unit(faces@m[:3,:3]))
    corners('Machined edge',blend)
    corners('Machined seat',seat)
    corners('Machined gasket',plate)
    chart=brush07.surface(me,new,m,STUDS,positions)
    heads.extend(extra)
    positions.extend(mounts)
    mesh=bpy.data.meshes.new('Flight deck | spun collars')
    pts,tris,zone=[],[],[]
    test=take in ('drySeat','bareSeat')
    for (v,t,k),part in zip(heads,positions):
        tris.extend(t+len(pts))
        pts.extend(v)
        if not test:
            d=(v[t].mean(1)-part['centre'])/part['r']
            height=d@np.array(part['n'])
            k=np.where((height<=.1101)&(k!=2),3,k)
        zone.extend(k)
    mesh.from_pydata(pts,[],tris)
    mesh.update()
    finishes=[('Crown',(.309,.289,.242),.36),('Bevel',(.45,.404,.326),.285),
              ('Groove',(.087,.069,.056),.514)]
    if not test:finishes.append(('Washer',(.18,.169,.14),.46))
    for name,rgb,r in finishes:
        mat,s,out=material('AUR | '+name)
        bs=s.set(s.node('BsdfPrincipled'),Base_Color=rgb,Roughness=r,Metallic=.831)
        if name=='Washer':brush07.lip(s,bs)
        else:brush07.crown(s,bs,len(mesh.materials))
        s.out(out,'Surface',bs.outputs[0])
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',np.asarray(zone,'i'))
    # 丸い頭のみ平滑化。座金では旋削した輪郭を残す。
    normals=np.asarray([poly.normal[:] for poly in mesh.polygons])
    blend=(normals@np.array(positions[0]['n'])>.94)&(np.asarray(zone)==0)
    mesh.polygons.foreach_set('use_smooth',blend)
    obj=bpy.data.objects.new(mesh.name,mesh)
    ob.users_collection[0].objects.link(obj)
    obj.parent=ship.root
    if take=='shadeOff':obj.visible_shadow=False
    if take=='bareRail':obj.hide_render=True
    return new,dict(components=positions,chart=chart,min_area=float(area.min()),moved=int(moved.sum()),
                    faces=int(len(tris)),seat=int((seat>.5).sum()),gasket=int((plate>.5).sum()))

def contours(ship,ob,take=''):
    me=ob.data
    p=local(ob,ship.root)
    p,press=hardware(ship,ob,p,take)
    x,y,z=p.T
    # 旧ショットのF204で文字と小さい印刷を背面まで投影。カメラとの相対座標は使わない。
    outside=smooth((abs(x)-.52)/.21)
    label=outside*smooth((y-13.38)/.29)*smooth((15.36-y)/.26)
    label*=smooth((z-.42)/.23)*smooth((1.53-z)/.22)
    attribute=me.attributes.new('Flight ink','FLOAT','POINT')
    attribute.data.foreach_set('value',label.astype('f'))
    assert np.sum(label>.97)>420
    # ガラス面からの距離を頂点ごとに測る。窓際に限定し、ねじ山や見切りは潰さない。
    close=np.flatnonzero((y>15.05)&(z>.1))
    d=np.full(len(p),1.)
    boundaries=[]
    for k,part in ship.items.items():
        if not k.startswith('AUR_glass_'):continue
        panel=local(part,ship.root)
        edges=panel[:-1]
        for a,b in zip(edges,np.roll(edges,-1,axis=0)):
            v=b-a
            r=p[close]-a
            t=np.clip((r@v)/(v@v),0.,1.)
            line=np.linalg.norm(r-v*t[:,None],axis=1)
            d[close]=np.minimum(d[close],line)
        boundaries.append(len(edges))
    assert sum(boundaries)>=28
    lip=smooth((.221-d)/.125)
    # ヘッドは外周の張り出しより高い。反対側も同じ位置関係を保護する。
    mounts=np.ones(len(p))
    mirror=p[close].copy()
    mirror[:,0]=np.abs(mirror[:,0])
    for x0,y0,z0,radius in STUDS:
        q=np.linalg.norm(mirror-[x0,y0,z0],axis=1)/radius
        mounts[close]=np.minimum(mounts[close],smooth((q-.84)/.61))
    reserve=me.attributes.new('Fastener seat','FLOAT','POINT')
    reserve.data.foreach_set('value',(1.-mounts).astype('f'))
    face=np.empty_like(p,dtype='f')
    me.vertices.foreach_get('normal',face.ravel())
    normals=unit(face.astype(float))
    adj=np.empty((len(me.edges),2),'i')
    me.edges.foreach_get('vertices',adj.ravel())
    adj=adj[np.max(lip[adj],axis=1)>.0001]
    ends=np.vstack([adj,adj[:,::-1]])
    i,j=ends.T
    # 二面角で重みを落とす。全エッジを一様に平滑化しない。
    length=np.linalg.norm(p[j]-p[i],axis=1)
    w=smooth(((normals[i]*normals[j]).sum(1)-.571)/.375)*np.exp(-.53*(length/.046)**2)
    count=np.bincount(i,weights=w,minlength=len(p))
    mask=count>.09
    n=normals
    for _ in range(10):
        mean=np.column_stack([np.bincount(i,weights=w*v[j],minlength=len(p))for v in n.T])
        n=np.where(mask[:,None],unit(mean+1.49*n+.15*normals),normals)
    tilt=np.degrees(np.arccos(np.clip((normals*n).sum(1),-1.,1.)))
    lip*=1.-.83*smooth((tilt-17.)/15.)
    rail=me.attributes.new('Frame rail','FLOAT','POINT')
    rail.data.foreach_set('value',lip.astype('f'))
    axis=me.attributes.new('Rail normal','FLOAT_VECTOR','POINT')
    axis.data.foreach_set('vector',n.astype('f').ravel())
    assert np.sum(lip>.5)>300
    return dict(label=int(np.sum(label>.9)),frame=int(np.sum(lip>.5)),boundaries=boundaries,
                studs=int((mounts<.5).sum()),screws=len(STUDS),press=press,
                tilt=np.percentile(tilt[lip>.5],[10,50,90]).tolist())

def paint(m,decorate,chart,take):
    s=Shader(m.node_tree)
    bs=craft.principled(m)
    keys=['Base Color','Roughness','Metallic','Normal','Coat Weight','Coat Roughness']
    saved={k:craft._source(s.tree,bs.inputs[k],'RGBA'if k=='Base Color'else 'VALUE')for k in keys}
    decorate()
    def now(k):
        return bs.inputs[k].links[0].from_socket
    ink=s.node('Attribute',attribute_name='Flight ink').outputs['Fac']
    rail=s.node('Attribute',attribute_name='Frame rail').outputs['Fac']
    # 距離だけで塗り分けない。原版の金属度マップで塗装との境界をサブ画素まで残す。
    seat=s.node('Attribute',attribute_name='Fastener seat').outputs['Fac']
    surface=s.node('RGBToBW',saved['Base Color']).outputs[0]
    nickel=s.mul(s.range(saved['Metallic'],.31,.842),s.range(surface,.242,.456,1.,0.))
    hardware=s.mul(seat,s.range(saved['Metallic'],.26,.84))
    rail=s.mul(rail,s.mul(nickel,s.add(1.,s.mul(-1.,seat))))
    ink=s.add(ink,s.mul(s.add(1.,s.mul(-1.,ink)),hardware))
    normal=s.node('Attribute',attribute_name='Rail normal').outputs['Vector']
    n=s.node('VectorTransform',normal,vector_type='NORMAL',convert_from='OBJECT',convert_to='WORLD')
    a=s.mul(rail,.917)
    original=s.plus(s.scale(saved['Normal'],ink),s.scale(now('Normal'),s.add(1.,s.mul(-1.,ink))))
    revised=s.plus(s.scale(n.outputs[0],a),s.scale(original,s.add(1.,s.mul(a,-1.))))
    vector=s.node('Attribute',attribute_name='Machined face').outputs['Vector']
    planar=s.node('VectorTransform',vector,vector_type='NORMAL',convert_from='OBJECT',convert_to='WORLD').outputs[0]
    edge=s.node('Attribute',attribute_name='Machined edge').outputs['Fac']
    boss=s.node('Attribute',attribute_name='Machined seat').outputs['Fac']
    gasket=s.node('Attribute',attribute_name='Machined gasket').outputs['Fac']
    planar,boss,normal_mask,swaged,polish=brush07.mottling(s,boss,planar,chart,take)
    # 左下の素地の研磨。三角面ごとの値を使わず、加工面にまたがる材質を柱座標で評価。
    level=brush07.spot(s,chart)
    edge=s.calc('MAXIMUM',s.mul(edge,normal_mask),swaged)
    revised=s.plus(s.scale(planar,edge),s.scale(revised,s.add(1.,s.mul(edge,-1.))))
    s.out(bs,'Normal',s.node('VectorMath',revised,operation='NORMALIZE').outputs['Vector'])
    # 文字は元の反射特性。枠の打ち出し面は艶を落としたニッケル仕上げ。
    for k in keys:
        if k=='Normal':continue
        v=now(k)
        if k=='Base Color':
            v=s.mix(s.mul(rail,.77),v,s.scale(saved[k],.771))
        if k=='Roughness':v=s.mix(rail,v,s.range(surface,.035,.25,.544,.435))
        if k=='Coat Weight':v=s.mix(rail,v,.025)
        if k=='Metallic':v=s.mix(rail,v,.748)
        v=s.mix(ink,v,saved[k])
        v=s.mix(boss,v,polish[k])
        repair={'Base Color':(.22,.211,.183),'Roughness':.482,'Metallic':.332,'Coat Weight':.015,'Coat Roughness':.43}
        v=s.mix(gasket,v,repair[k])
        colour=k=='Base Color'and take!='seatGloss'
        gloss=k in ('Roughness','Metallic')and take=='seatGloss'
        if colour or gloss:
            # 比較撮影で粗さだけを変えても角が立つ。地金のみを座金外周と同じ明度にする。
            face={'Base Color':(.27,.252,.224)if take=='seatColor'else (.177,.164,.148),'Roughness':.43,'Metallic':.48}
            v=s.mix(level,v,face[k])
        s.out(bs,k,v)

def reflection(ship):
    # 右前の合わせガラス。反射用の照明板を船外側の固定位置に置く。
    # 局所法線とカメラからの入射方向で映し、透過視線や直射光路は一切遮らない。
    obj=ship.items['AUR_glass_fwd_flank_1']
    assert np.max(np.abs(matrix(obj,ship.root)-np.eye(4)))<1e-4
    pts=local(obj,ship.root)
    face=np.array([f.vertices[:] for f in obj.data.polygons])
    a,b,c=face.T
    plane=unit(np.cross(pts[b]-pts[a],pts[c]-pts[a]).sum(0))
    assert plane[0]>.6 and plane[2]>.6
    old=np.array([v.normal[:]for v in obj.data.vertices])
    revised=unit(.84*plane+.16*old)
    obj.data.polygons.foreach_set('use_smooth',np.ones(len(face),bool))
    obj.data.normals_split_custom_set_from_vertices(revised.tolist())
    # 実測された斜めのガラス面に合わせ、短い反射帯とヘアラインの縁を設ける。
    ray=unit(np.array([.09,.67,.74]))
    u=unit(np.cross([0.,0.,1.],ray))
    v=unit(np.cross(ray,u))
    center=pts.mean(0)+3.4*ray
    start=center+u*.31-v*.19
    e=unit(.86*u+.51*v)
    cross=np.cross(ray,e)
    rects=[(-.64,.37,-.077,.08,.756),(-.71,.44,.156,.18,1.33),
           (-.672,-.35,-.164,-.097,.34),(-.055,.3,-.174,-.116,.393)]
    verts=[]
    for l,r,bot,top,_ in rects:
        for x,y in [(l,bot),(r,bot),(r,top),(l,top)]:
            verts.append(start+x*e+y*cross)
    me=bpy.data.meshes.new('External reflection | daylight')
    me.from_pydata(verts,[],[(i*4,i*4+1,i*4+2,i*4+3)for i in range(len(rects))])
    me.update()
    card=bpy.data.objects.new('Glazing bounce | softbox',me)
    ship.group.objects.link(card)
    card.parent=ship.root
    card.visible_camera=card.visible_shadow=card.visible_transmission=False
    card.visible_diffuse=card.visible_volume_scatter=False
    card.visible_glossy=True
    for index,(_,_,_,_,power) in enumerate(rects):
        mat,s,out=material('Edge strip | optical return')
        mat.cycles.emission_sampling='NONE'
        s.out(out,'Surface',s.node('Emission',(.569,.757,1.,1.),power).outputs[0])
        me.materials.append(mat)
        me.polygons[index].material_index=index
    return dict(plane=plane.tolist(),surface=pts.tolist(),center=start.tolist(),cards=rects)
