"""支給の骨・指腹・筆圧を保ち、遊んでいる皮膚と左袖口を細分後に整える。"""
import bpy
import numpy as np
from designer_source import BODY, RIG
from materials import Shader
from workshop import drive
from finish29 import layer, blend, bump

PREFIX='K40 '
BAND='Sleeve turnback'

def read(mesh,key):
    a=mesh.attributes[key]
    vector=a.data_type=='FLOAT_VECTOR'
    x=np.empty((len(mesh.vertices),3) if vector else len(mesh.vertices),'f')
    a.data.foreach_get('vector' if vector else 'value',x.ravel())
    return x

def fields(sc):
    body=sc.objects[BODY]
    mesh=body.data
    names=[g.name for g in body.vertex_groups]
    tags=np.array([names[max(v.groups,key=lambda w:w.weight).group] if v.groups else '' for v in mesh.vertices])
    def put(name,data):
        assert not mesh.attributes.get(PREFIX+name)
        a=mesh.attributes.new(PREFIX+name,'FLOAT','POINT')
        a.data.foreach_set('value',np.ascontiguousarray(data,'f'))
    def ease(x):
        x=np.clip(x,0.,1.)
        return x*x*(3.-2.*x)
    def peak(x,width):
        return np.exp(-(x/width)**2)
    arm=read(mesh,'Bench arm')
    cloth=read(mesh,'Cuff weave')
    fore=(cloth==0)&np.isin(tags,['L_Forearm','R_Forearm'])
    left=tags=='L_Forearm'
    right=tags=='R_Forearm'
    hand=np.isin(tags,['L_Hand','R_Hand'])
    digit=np.zeros(len(tags),bool)
    mass=np.zeros(len(tags))
    warmth=np.zeros(len(tags))
    # 関節中心に沿う側面の膨らみと節間の絞り。指腹は薄くしない。
    rig=sc.objects[RIG]
    rest=np.c_[read(mesh,'position'),np.ones(len(tags))]@np.array(rig.matrix_world.inverted()@body.matrix_world).T
    plate=read(mesh,'NB plate')
    tendon=np.zeros(len(tags))
    for side,sign in [('L',1),('R',-1)]:
        # 手首背側から四指の中手骨頭へ向かう伸筋腱。背と掌を骨軸で分ける。
        palm=tags==side+'_Hand'
        x,y,z=arm[palm].T
        for j,(end,stop) in enumerate(((25,105),(3,108),(-17,104),(-38,91))):
            u=np.clip(y/stop,0.,1.)
            axis=end*(.42+.58*u)-5.*(1.-u)
            if sign<0:axis+=(-5.,-2.,-2.,5.)[j]
            reach=ease((y-5.)/47.)*ease((stop+13.-y)/23.)
            dorsal=ease((sign*z+12.+.06*y)/16.)
            ridge=peak(x-axis,5.+u*2.)
            head=peak(y-stop+4.,10.)*peak(x-end,9.)
            tendon[palm]+=dorsal*(reach*ridge+.88*head)
            warmth[palm]+=dorsal*.77*head
        mass[palm]=.98*tendon[palm]
        for j,name in enumerate(('Index','Mid','Ring','Pinky','Thumb')):
            root=side+'_'+name
            m=np.char.startswith(tags,root)
            digit|=m
            def local(k):
                bone=rig.data.bones[root+str(k)]
                p=(rest[m]@np.array(bone.matrix_local.inverted()).T)[:,:3]
                return (p*1000.*rig.matrix_world.to_scale().x).T
            _,base,root_z=local(1)
            x,pip,z=local(2)
            u,v,w=plate[m].T
            a,dip,b=local(3)
            length=dip.max()
            # 隣の骨と平均した背側軸を使い、屈曲している原型の側面にもつなぐ。
            back=ease((sign*np.where(dip>-7,b,z)+5.)/9.)
            width=ease((np.abs(u)-.26)/.92)
            pip_bulge=peak(pip+.09*x,6.6)
            dip_bulge=peak(dip-.08*a,5.)
            valleys=peak(pip+15.,11.)+.87*peak(dip+12.,8.1)
            tip=peak(dip-.59*length,10.)
            hump=peak(base-1.,10.)
            ratio=(1.,1.06,.94,.81,.91)[j]
            mass[m]=ratio*back*((.93*pip_bulge+.60*dip_bulge-.96*valleys)*(.52+.48*width)
                                  -tip*width*(1.27 if side=='L' else .57)
                                  +.94*hump*ease((sign*root_z-1.)/8.)
                                  +.36*peak(u,.83)*peak(v,.85)*ease(w/.48))
            warmth[m]=np.clip(.92*pip_bulge+.77*dip_bulge+.51*hump+.32*tip,0.,1.)
    put('skin',fore|hand|digit)
    put('digit',digit)
    put('tendon',tendon)
    put('flesh',mass)
    put('flush',warmth)
    put('head',np.isin(tags,['Head','Neck']))
    put('left',left&fore)
    put('right',right&fore)
    put('L fingers',digit&np.char.startswith(tags,'L_'))
    put('R fingers',digit&np.char.startswith(tags,'R_'))
    # 右腕の320点と隣接法線を凍結。左は袖の折り返し側まで滑らかにする。
    y=arm[:,1]
    put('smooth',fore*(.88*left*ease((-y-43.)/74.)*ease((y+176.)/43.)+
                       .26*right*ease((-y-22.)/39.)*ease((y+89.)/22.)))
    put('seam',np.isin(tags,['L_Forearm','L_Upperarm'])*(cloth>.01)*ease((y+225.)/54.))
    mesh.update()

def subjects(sc):
    import frame04
    def mesh(key):
        return next(o for o in sc.objects[key].children_recursive if o.type=='MESH')
    return dict(pen=mesh(frame04.room.PENCIL),rule=mesh(frame04.room.RULER))

def sculpt(sc):
    body=sc.objects[BODY]
    unit=.001/body.matrix_world.to_scale().x
    mod=body.modifiers.new(PREFIX+'Profile','NODES')
    group=mod.node_group=bpy.data.node_groups.new(PREFIX+'Profile','GeometryNodeTree')
    for side in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=side,socket_type='NodeSocketGeometry')
    new=group.nodes.new
    def link(n,key,value):
        if hasattr(value,'is_output'):group.links.new(value,n.inputs[key])
        else:n.inputs[key].default_value=value
    def attr(key):
        n=new('GeometryNodeInputNamedAttribute')
        n.data_type='FLOAT'
        link(n,'Name',PREFIX+key)
        return n.outputs['Attribute']
    def calc(op,a,b):
        n=new('ShaderNodeMath')
        n.operation=op
        link(n,0,a)
        link(n,1,b)
        return n.outputs[0]
    def vec(op,a,b):
        n=new('ShaderNodeVectorMath')
        n.operation=op
        link(n,0,a)
        link(n,'Scale' if op=='SCALE' else 1,b)
        return n.outputs[0]
    def mul(a,b):return calc('MULTIPLY',a,b)
    def scale(a,b):return vec('SCALE',a,b)
    def ease(value,a,b):
        n=new('ShaderNodeMapRange')
        n.interpolation_type='SMOOTHERSTEP'
        for i,v in enumerate([value,unit*a,unit*b,0.,1.]):link(n,i,v)
        return n.outputs[0]
    pos=new('GeometryNodeInputPosition').outputs[0]
    store=new('GeometryNodeStoreNamedAttribute')
    store.data_type='FLOAT_VECTOR'
    store.domain='POINT'
    link(store,'Geometry',new('NodeGroupInput').outputs[0])
    link(store,'Name',PREFIX+'before')
    link(store,'Value',pos)
    geo=store.outputs[0]
    def part(key):
        n=new('GeometryNodeSeparateGeometry')
        n.domain='POINT'
        link(n,'Geometry',geo)
        link(n,'Selection',calc('GREATER_THAN',attr(key),.39))
        return n.outputs[0]
    def distance(target):
        n=new('GeometryNodeProximity')
        n.target_element='FACES'
        link(n,0,target)
        return n.outputs
    # 実際の接触面までの距離で絞りを解除し、指先が離れるときも連続させる。
    guard=distance(part('head'))['Distance']
    for o in [*subjects(sc).values(),sc.objects['WS_Blueprint_Sheet']]:
        source=new('GeometryNodeObjectInfo')
        source.transform_space='RELATIVE'
        link(source,'Object',o)
        guard=calc('MINIMUM',guard,distance(source.outputs['Geometry'])['Distance'])
    strength=mul(attr('flesh'),ease(guard,5.,11.))
    normal=new('GeometryNodeInputNormal').outputs[0]
    delta=scale(normal,mul(strength,unit))
    blur=new('GeometryNodeBlurAttribute')
    blur.data_type='FLOAT_VECTOR'
    link(blur,'Value',pos)
    link(blur,'Iterations',10)
    smooth=vec('SUBTRACT',blur.outputs[0],pos)
    clear=calc('MINIMUM',guard,distance(part('seam'))['Distance'])
    delta=vec('ADD',delta,scale(smooth,mul(attr('smooth'),ease(clear,9.,22.))))
    move=new('GeometryNodeSetPosition')
    link(move,'Geometry',geo)
    link(move,'Offset',delta)
    link(new('NodeGroupOutput'),'Geometry',move.outputs[0])
    assert all(l.is_valid for l in group.links)
    return mod

def skin(sc):
    s=Shader(sc.objects[BODY].active_material.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED' and n.label!='NB middle dermis')
    def field(key):return s.node('Attribute',attribute_name=PREFIX+key).outputs['Fac']
    def previous(key):return next(n.outputs[0] for n in s.tree.nodes if n.label=='NB '+key)
    mul,add,r=s.mul,s.add,s.range
    region=r(field('skin'),.015,.95)
    finger=r(field('digit'),.08,.94)
    rest=s.node('Attribute',attribute_name='NB rest').outputs['Vector']
    # 全腕で変形前のmm座標を共有。方向性のある旧ブラシとUV島の段差を除く。
    hue=layer(s,rest,.046,3.,37.)
    pore=layer(s,rest,.81,2.,42.)
    grain=layer(s,rest,.232,2.,14.)
    spots=mul(r(grain,.68,.81),r(hue,.43,.79))
    # 第一・第二関節を別々の骨原点から取る。原版の末節専用範囲を越えた溝も拾う。
    x,pip,dip=s.node('SeparateXYZ',s.node('Attribute',attribute_name='NB joint').outputs['Vector']).outputs[:3]
    def furrow(axis,skew):
        dist=add(axis,add(mul(x,add(skew,mul(.015,x))),mul(.86,grain)))
        def groove(v,width):return r(s.calc('ABSOLUTE',v),0.,width,1.,0.)
        return mul(r(s.calc('ABSOLUTE',x),4.,11.,1.,0.),
                   add(groove(dist,1.28),mul(.55,groove(add(dist,2.6),.93))))
    line=add(furrow(pip,.12),mul(.81,furrow(dip,-.07)))
    lines=mul(r(field('digit'),.84,.999),line)
    plate=mul(previous('nail'),finger)
    edge=mul(previous('rim'),finger)
    free=previous('free')
    pigment=s.mix(r(hue,.18,.83),(.371,.134,.082),(.473,.191,.121))
    pigment=s.mix(mul(.57,field('flush')),pigment,(.46,.097,.071))
    pigment=s.scale(pigment,add(1.,mul(.088,field('tendon'))))
    pigment=s.mix(mul(.47,spots),pigment,(.205,.068,.037))
    pigment=s.scale(pigment,r(grain,.13,.86,.919,1.08))
    pigment=s.mix(mul(.42,lines),pigment,(.134,.031,.022))
    # 爪床、甘皮の影、先端の白い縁で反射幅と散乱の深さを変える。
    pigment=s.mix(mul(.84,edge),pigment,(.208,.061,.047))
    bed=s.mix(r(pore,.19,.8),(.486,.205,.167),(.566,.252,.207))
    bed=s.mix(free,bed,(.751,.513,.342))
    pigment=s.mix(plate,pigment,bed)
    height=add(add(mul(.26,pore),mul(.15,grain)),mul(2.32,field('tendon')))
    height=blend(s,finger,height,add(mul(.85,previous('height')),mul(-.39,lines)))
    relief=bump(s,s.node('NewGeometry').outputs['Normal'],height,.000215)
    def normal(key):
        return s.plus(s.scale(drive(p,key),add(1.,mul(-1.,region))),s.scale(relief,region))
    def channel(key,val):return blend(s,region,drive(p,key),val)
    s.set(p,Base_Color=s.mix(region,drive(p,'Base Color'),pigment),
          Normal=normal('Normal'),Coat_Normal=normal('Coat Normal'),
          Roughness=channel('Roughness',blend(s,plate,r(grain,.18,.81,.46,.63),.294)),
          Coat_Weight=channel('Coat Weight',mul(.176,plate)),
          Coat_Roughness=channel('Coat Roughness',.278),
          Subsurface_Weight=channel('Subsurface Weight',blend(s,plate,.193,.065)),
          Specular_IOR_Level=channel('Specular IOR Level',blend(s,plate,.256,.388)),
          Sheen_Weight=channel('Sheen Weight',blend(s,plate,.048,0.)))
    # 右中指に限定された旧散乱層も、同じ皮膚を通して節の陰を拾う。
    mid=next(n for n in s.tree.nodes if n.label=='NB middle dermis')
    s.set(mid,Base_Color=s.mix(region,drive(mid,'Base Color'),pigment),
          Subsurface_Weight=blend(s,region,drive(mid,'Subsurface Weight'),.46),Normal=s.plus(s.scale(drive(mid,'Normal'),add(1.,mul(-1.,region))),s.scale(relief,region)))
    s.tree.update_tag()
    assert all(l.is_valid for l in s.tree.links)

def install(shot):
    import frame04
    from turnback09 import ROOT
    fields(shot.sc)
    mod=sculpt(shot.sc)
    skin(shot.sc)
    sew(shot)
    original=frame04.mesh_probe
    def frozen(sh,f):
        # 従来の全点照合を残す。実際の撮影形状は別途 measure で記録する。
        if not (ROOT/f'motion12/{round(f*32):07}.npz').exists():return None
        assert mod.show_viewport and mod.show_render
        try:
            mod.show_viewport=False
            return original(sh,f)
        finally:
            mod.show_viewport=True
            sh.office.update()
    frame04.mesh_probe=frozen
    shot.office.update()

def measure(shot):
    """露光中央。原型と変形後を同一座標、同一三角形で比較する。単位はmm。"""
    from mathutils.bvhtree import BVHTree
    from desk_check import faces
    from turnback09 import ROOT
    import hashlib
    sc=shot.sc
    shot.office.update()
    graph=shot.office.depsgraph
    body=sc.objects[BODY].evaluated_get(graph)
    m=body.data
    unit=1000.*body.matrix_world.to_scale().x
    result=dict(frame=sc.frame_current_final,sha256={},contacts={})
    assert body.modifiers[PREFIX+"Profile"].show_render
    def geometry(name,obj):
        # 各頂点署名は変換行列・頂点列を含む。
        raw=read(obj.data,'position')
        result['sha256'][name]=hashlib.sha256(raw.tobytes()+np.array(obj.matrix_world).tobytes()).hexdigest()
        mat=np.linalg.inv(np.array(body.matrix_world,float))@np.array(obj.matrix_world,float)
        return unit*(raw@mat[:3,:3].T+mat[:3,3]),faces(obj.data)
    p,tri=geometry('body',body)
    q=read(m,PREFIX+'before').astype(float)*unit
    dx=np.linalg.norm(p-q,axis=1)
    region={k:read(m,PREFIX+k)>.45 for k in ('head','L fingers','R fingers','left','right','seam')}
    result['max_mm']={k:round(float(dx[mask].max()),6) for k,mask in region.items()}
    result['anchor_mm']=float(dx[np.load(ROOT/'turnbackF.npz')['ix']].max())
    def surface(x,t):
        subset,index=np.unique(t.ravel(),return_inverse=True)
        return BVHTree.FromPolygons(x[subset].tolist(),index.reshape(-1,3).tolist(),all_triangles=True)
    def patch(x,k):return surface(x,tri[region[k][tri].sum(1)>=2])
    def test(name,key,bvh,old=None):
        mask=region[key]
        def distances(tree,x):
            # 距離2mm以内の全点と、離れているときの最寄り点を保存。
            points=x[mask]
            if name=='hem':return np.array([tree.find_nearest(v)[3] for v in points])
            center=tree.find_nearest(points.mean(0))[0]
            order=np.argsort(((points-center)**2).sum(1))
            values=np.full(len(points),1.e6)
            limit=1.e6
            for i in order:
                d=tree.find_nearest(points[i],limit)[3]
                if d is not None:
                    values[i]=d
                    limit=max(2.1,min(limit,d+.0001))
            return values
        a=distances(old or bvh,q)
        b=distances(bvh,p)
        result['contacts'][name]=dict(before=float(a.min()),after=float(b.min()),near_shift=float(np.max(dx[mask][a<2.],initial=0.)),
            near_mm=float(np.max(np.abs(a-b)[a<2.],initial=0.)),
            hits_before=len(patch(q,key).overlap(old or bvh)),hits_after=len(patch(p,key).overlap(bvh)))
        if name=='hem':
            result['contacts'][name].update(median=[float(np.median(s)) for s in (a,b)])
    for key,o in subjects(sc).items():
        test(key,'L fingers' if key=='rule' else 'R fingers',surface(*geometry(key,o.evaluated_get(graph))))
    test('chin','L fingers',patch(p,'head'))
    test('band','right',surface(*geometry('band',sc.objects[BAND].evaluated_get(graph))))
    test('hem','seam',patch(p,'left'),patch(q,'left'))
    linen,panels=geometry('linen',sc.objects[LEFT].evaluated_get(graph))
    forearm=patch(p,'left')
    fabric=surface(linen,panels)
    result['linen']=dict(intersections=len(fabric.overlap(forearm)),gap_mm=min(forearm.find_nearest(x)[3] for x in linen))
    from frame04 import LOCATION,ROTATION
    from desk_check import SHEET,TABLE
    def table(x):
        mat=np.array(body.matrix_world,float)
        raw=x@mat[:3,:3].T/unit+mat[:3,3]
        local=(raw-np.array(LOCATION))@np.array(ROTATION.to_matrix())
        u,v,w=local.T
        def gap(rect):
            x0,x1,y0,y1,z=rect
            use=(u>=x0)&(u<x1)&(v>=y0)&(v<y1)
            return float(1000.*np.min(w[use]-z,initial=10.))
        return min(gap(SHEET),gap(TABLE))
    clearance=table(linen)
    result['linen']['desk_mm']=clearance if clearance<10000. else None
    result['linen']['self_hits']=sum(1 for i,j in fabric.overlap(fabric)
                                      if i<j and not set(panels[i]).intersection(panels[j]))
    hands=region['L fingers']|region['R fingers']
    result['desk_mm']=[table(x[hands]) for x in (q,p)]
    # 元々の縮退面を除外し、変位した面での法線反転を数える。
    selected=tri[dx[tri].max(1)>.0001]
    def norm(x):
        a,b,c=x[selected].transpose(1,0,2)
        return np.cross(b-a,c-a)
    n=norm(q)
    flipped=selected[((n*norm(p)).sum(1)<0)&(np.linalg.norm(n,axis=1)>.001)]
    result['flips']=len(flipped)
    if len(flipped):result['reversed']=flipped.tolist()
    return result

LEFT='K40 linen turnback'

def sew(shot):
    """右折返しと同じ面上の補間で左袖を綴じる。素材の山は腕を曲げてもずれない。"""
    from desk_check import faces
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    sc=shot.sc
    right=sc.objects[BAND]
    body=sc.objects[BODY]
    shot.office.update()
    mesh=body.evaluated_get(shot.office.depsgraph).data
    xyz=read(mesh,'Bench arm').astype(float)
    tri=faces(mesh)
    patch=tri[(read(mesh,PREFIX+'left')[tri]>.28).all(1)]
    surface=BVHTree.FromPolygons(xyz.tolist(),patch.tolist(),all_triangles=True)
    # 腕の長軸、肌から布の高さ。内側への返しに厚みを持たせる。
    profile=[(-203,1.75),(-203,3.9),(-200,7.),(-194,9.8),(-188,10.8),(-180,10.1),
             (-173,8.4),(-167,8.2),(-163,9.2),(-160,10.1),(-155,9.7),(-149,8.),
             (-144,7.1),(-142,7.4),(-140,7.5),(-138,6.5),(-137,4.8),(-137,3.),
             (-138,2.2),(-140,1.8)]
    n=88
    indices=[]
    weights=[]
    height=[]
    weave=[]
    quads=[]
    for j,(along,h) in enumerate(profile):
        for i in range(n):
            t=i*2*np.pi/n
            c,s=np.cos(t),np.sin(t)
            y=along+np.clip((along+203)/25.,0.,1.)*(3.2*np.sin(2.*t+.48)+1.6*np.cos(3.*t+.06*along))
            p,_,idx,_=surface.ray_cast(Vector((10.,y,-4.)),Vector((c,0.,s)))
            assert p is not None,(i,j,y)
            a,b,d=xyz[patch[idx]]
            u,v=np.linalg.lstsq(np.stack((b-a,d-a),1),np.array(p)-a,rcond=None)[0]
            indices.append(patch[idx])
            weights.append([1.-u-v,u,v])
            height.append(h*(1.+.081*np.cos(5.*t+.029*along)+.093*np.sin(3.*t-.11*along)))
            weave.append((.058*c,.058*s,.001*(y+203)))
            if j:
                k=j*n+i
                nxt=j*n+(i+1)%n
                quads.append((k-n,k,nxt,nxt-n))
    data=bpy.data.meshes.new(LEFT)
    data.from_pydata([(0.,0.,0.)]*len(height),[],quads)
    data.shade_smooth()
    def put(key,mode,array):
        a=data.attributes.new(key,mode,'POINT')
        a.data.foreach_set('vector' if mode=='FLOAT_VECTOR' else 'value',
                           np.ascontiguousarray(array,'i' if mode=='INT' else 'f').ravel())
    for k in range(3):
        put('v'+str(k),'INT',np.array(indices)[:,k])
        put('b'+str(k),'FLOAT',np.array(weights)[:,k])
    put('loft','FLOAT',np.array(height)*.001/body.matrix_world.to_scale().x)
    put('Weave','FLOAT_VECTOR',weave)
    data.materials.append(right.active_material)
    ob=right.copy()
    ob.data=data
    ob.name=LEFT
    assert ob.name==LEFT
    for collection in right.users_collection:collection.objects.link(ob)
    shot.office.update()

def include_in_matte():
    import occupied
    if getattr(occupied.collect,'left_turnback',False):return
    original=occupied.collect
    def collect(shot,names):
        return original(shot,[*names,LEFT] if BODY in names and LEFT not in names else names)
    collect.left_turnback=True
    occupied.collect=collect
