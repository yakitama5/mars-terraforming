"""I02d 体表の評価頂点から新しい毛を出し、傷んだ獣皮を腕の色から分離する。"""
import bpy
import grip
import numpy as np
from materials import Shader
from footing import FUR,get_xyz
from daylight import feed

COVER='Winter coat • locks over the ridge'


def step(x):
    p=np.clip(x,0.,1.)
    return p*p*(3-2*p)


def scalar(mesh,name,data=None):
    attr=mesh.attributes.get(name)
    if data is None:
        v=np.zeros(len(mesh.vertices),'f')
        if attr is not None:attr.data.foreach_get('value',v)
        return v
    if attr is None:attr=mesh.attributes.new(name,'FLOAT','POINT')
    attr.data.foreach_set('value',np.asarray(data,'f').ravel())


def cover(xyz,index):
    x,y,z=xyz.T
    # 元モデルの肩と上腕の座標系が少しずつ異なる。上腕の近位で、背中側の肩掛けだけに絞る。
    x=x+(.003,0.,.018)[index]
    dorsum=step((-x-.018)/.024)
    collar=step((z-.612)/.049)*step((.819-z)/.035)
    shoulder=step((.199-np.abs(y))/.030)
    return dorsum*collar*shoulder


def separate(obj,index):
    mesh=obj.data
    points=get_xyz(mesh.vertices)
    pelt=np.maximum(cover(points,index),scalar(mesh,'rust_mantle_pursuit'))
    arm=scalar(mesh,'Forearm exposure')
    exposed=arm*(1-step(pelt/.68))
    scalar(mesh,'Arm only',exposed)
    scalar(mesh,'Pelt only',pelt)
    scalar(mesh,'Forearm exposure',exposed)
    # 肘と革の縁は隣接頂点の折れを抑える。ウェイトや掌、投槍の接点は変更しない。
    x,y,z=points.T
    elbow=exposed*step((.047-abs(z-.627))/.026)*step((abs(y)-.142)/.025)
    edges=np.empty((len(mesh.edges),2),'i')
    mesh.edges.foreach_get('vertices',edges.ravel())
    amount=.46*elbow+.52*pelt*step((abs(y)-.105)/.036)
    # UV縫い目では別頂点の隣接を統合する。皮膚と衣装の材質は従来通り分ける。
    # 非対称な端部の移動も同じ群の各頂点へ渡し、逆光での隙間を防ぐ。
    lift=step((abs(y)-.125)/.047)*pelt
    from sew import closed_delta
    offset=np.column_stack((.0032*lift,-.003*np.sign(y)*lift*(1+.23*np.cos(200*z)),-.002*lift))
    import olecranon
    curve,knot,weight=olecranon.joint(obj,points,edges,index)
    scalar(mesh,'Elbow only',exposed*knot)
    offset+=curve
    delta=closed_delta(points,edges,amount,offset,steps=5)
    q=points+delta
    if mesh.shape_keys:
        for key in mesh.shape_keys.key_blocks:
            key.data.foreach_set('co',(get_xyz(key.data)+delta).astype('f').ravel())
    mesh.vertices.foreach_set('co',q.astype('f').ravel())
    mesh.update()
    # 縁から裏へ回る部分に、なめした革の繊維と粗さを残す。
    mat=obj.active_material
    s=Shader(mat.node_tree)
    bs=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    p=s.node('Attribute',attribute_name='Pelt only').outputs['Fac']
    v=s.node('TexCoord').outputs['Generated']
    grain=s.noise(s.vec('MULTIPLY',v,(1.4,2.,.58)),91,3,.66,.41)
    worn=s.range(s.noise(v,28,4,.6,.31),.25,.74)
    leather=s.mix(worn,(.070,.023,.009),(.202,.076,.028))
    leather=s.vec('MULTIPLY',leather,s.mix(grain,(.52,.49,.42),(1.44,1.29,1.18)))
    rust=s.node("Attribute",attribute_name="rust_mantle_pursuit").outputs["Fac"]
    leather=s.mix(s.mul(.78,rust),leather,feed(bs,"Base Color"))
    bump=s.node('Bump')
    s.set(bump,Distance=.0013,Strength=.53,Height=grain)
    s.set(bs,Base_Color=s.mix(p,feed(bs,'Base Color'),leather),Normal=s.mix(p,feed(bs,'Normal'),bump.outputs[0]),
          Sheen_Weight=s.add(feed(bs,'Sheen Weight'),s.mul(.24,p)),
          Roughness=s.add(feed(bs,'Roughness'),s.mul(.092,p)),
          Subsurface_Weight=s.mul(feed(bs,'Subsurface Weight'),s.add(1.,s.mul(p,-1.))))
    olecranon.pores(s,bs)
    return dict(arm=int((exposed>.5).sum()),leather=int((pelt>.5).sum()),moved=int((np.linalg.norm(delta,axis=1)>.0005).sum()),weights=weight)


def anchors(obj,skin):
    # 体表の shape key とリグを適用した後に座標と法線を読む。背と腰の膨らみに隙間を作らない。
    tree=bpy.data.node_groups.new('Winter roots','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    node=tree.nodes.new
    link=tree.links.new
    geometry=node('NodeGroupInput').outputs[0]
    body=node('GeometryNodeObjectInfo')
    body.inputs['Object'].default_value=skin
    body.transform_space='RELATIVE'
    def attr(name,dtype):
        q=node('GeometryNodeInputNamedAttribute')
        q.data_type=dtype
        q.inputs['Name'].default_value=name
        return q.outputs['Attribute']
    index=attr('Root vertex','INT')
    def read(source):
        sample=node('GeometryNodeSampleIndex')
        sample.domain='POINT'
        sample.data_type='FLOAT_VECTOR'
        link(body.outputs['Geometry'],sample.inputs['Geometry'])
        link(index,sample.inputs['Index'])
        link(node(source).outputs[0],sample.inputs['Value'])
        return sample.outputs['Value']
    point=read('GeometryNodeInputPosition')
    normal=read('GeometryNodeInputNormal')
    path=attr('Path','FLOAT_VECTOR')
    offset=attr('Rise','FLOAT')
    s=Shader(tree)
    line=s.vec('SUBTRACT',path,s.scale(normal,s.vec('DOT_PRODUCT',path,normal)))
    new=node('GeometryNodeSetPosition')
    link(geometry,new.inputs['Geometry'])
    link(point,new.inputs['Position'])
    link(s.plus(line,s.scale(normal,offset)),new.inputs['Offset'])
    link(new.outputs[0],node('NodeGroupOutput').inputs[0])
    obj.modifiers.new('Surface roots','NODES').node_group=tree


def guard_layer(sc):
    original=sc.objects[FUR]
    skin=original.parent
    xyz=get_xyz(skin.data.vertices)
    x,y,z=xyz.T
    rng=np.random.default_rng(72723)
    def sample(test,number):
        valid=np.flatnonzero(test)
        return rng.choice(valid,min(number,len(valid)),replace=False)
    rump=sample((x<-.18)&(z>.405)&(z<.67),10300)
    ridge=sample((x>=-.18)&(x<.264)&(z>.518),8600)
    foot=sample((x>.046)&(x<.23)&(z>.088)&(z<.24),7900)
    ids=np.r_[rump,ridge,foot]
    n=len(ids)
    x,y,z=xyz[ids].T
    low=z<.27
    curl=np.sin(63*z-78*y+48*x)+.48*np.cos(96*y+80*x+92*z)
    lift=np.clip((z-.45)/.19,0,1)
    # 長い房と短毛を分け、尾へ下る毛を腰の境界まで被せる。
    flow=np.column_stack([-.78+.31*curl,.25*curl+np.sign(y)*(.25+.56*lift),-1+.4*lift])
    flow[low,0]=-.38+curl[low]*.61
    flow[low,1]=.42+.52*curl[low]
    flow+=rng.normal(0,.115,flow.shape)
    flow/=np.linalg.norm(flow,axis=1,keepdims=True)
    free=rng.random(n)<.21
    length=np.where(low,.036,.067)*rng.uniform(.66,1.25,n)*np.where(free,1.25,1.)*(1+.13*curl)
    # 鼻先の巻き込みと前脚内側は短い産毛。足首の長毛が鼻に続かないよう漸減させる。
    length*=np.where(low,.12+.88*step((abs(y)-.017)/.025),1.)
    side=np.column_stack([-flow[:,1],flow[:,0],np.zeros(n)])
    width=np.where(low,.00052,.00125)*rng.uniform(.42,1.2,n)*np.where(free,.58,1.)
    t=np.array([0,.23,.50,.77,1])[None,:,None]
    path=t*flow[:,None,:]+np.sin(t*np.pi)*side[:,None,:]*curl[:,None,None]*.135
    path*=length[:,None,None]
    cross=rng.normal(size=(n,3))
    cross=np.cross(flow,cross)
    cross/=np.linalg.norm(cross,axis=1)[:,None]
    spread=cross[:,None,:]*width[:,None,None]*(1-t**1.4*.983)
    points=np.stack([path-spread,path+spread],axis=2).reshape(-1,3)
    arch=np.sin(t[0,:,0]*2.51)
    offset=length[:,None]*arch[None,:]*np.where(free,.49,.32)[:,None]-.00022
    face=(np.arange(n)[:,None,None]*10+2*np.arange(4)[None,:,None]+np.array([0,1,3,2])).reshape(-1,4)
    mesh=bpy.data.meshes.new(COVER)
    mesh.from_pydata((points+np.repeat(xyz[ids],10,axis=0)).tolist(),[],face.tolist())
    mesh.attributes.new('Root vertex','INT','POINT').data.foreach_set('value',np.repeat(ids,10).astype('i'))
    mesh.attributes.new('Path','FLOAT_VECTOR','POINT').data.foreach_set('vector',points.astype('f').ravel())
    scalar(mesh,'Rise',np.repeat(offset,2))
    scalar(mesh,'strand_shade',np.repeat(.28+.42*t[0,:,0][None,:]+.105*curl[:,None],2))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(face),bool))
    mesh.materials.append(original.active_material)
    mesh.update()
    obj=bpy.data.objects.new(COVER,mesh)
    for group in original.users_collection:group.objects.link(obj)
    obj.parent=skin
    anchors(obj,skin)
    for f,state in [(489,True),(490,False)]:
        obj.hide_render=state
        obj.keyframe_insert('hide_render',frame=f)
    return dict(rump=len(rump),ridge=len(ridge),ankle=len(foot),loose=int(free.sum()))


def cuff(obj):
    keys=obj.data.shape_keys.key_blocks
    raw=get_xyz(keys[0].data).reshape(-1,4,2,3)
    current=get_xyz(keys['Uneven cover and ankle breaks'].data).reshape(raw.shape)
    root=raw[:,0].mean(axis=1)
    x,y,z=root.T
    rng=np.random.default_rng(940)
    wave=np.sin(106*z+84*x-54*y+.77*np.cos(90*y))
    follow=step((z-.07)/.056)*step((.37-z)/.14)
    t=np.linspace(0.,1.,4)[None,:,None,None]
    arc=(.56*wave+.31*np.cos(137*x-53*z)+rng.normal(0,.21,len(x)))*follow
    axis=np.column_stack((y-np.sign(y)*.158,np.where(x>0,.111,-.302)-x,np.zeros(len(x))))
    axis/=np.maximum(.01,np.linalg.norm(axis,axis=1,keepdims=True))
    length=np.linalg.norm(raw[:,-1].mean(axis=1)-root,axis=1)
    curl=(.77*t+np.sin(t*3.15)*.29)*axis[:,None,None,:]*(arc*length)[:,None,None,None]
    tail=raw-root[:,None,None,:]
    scale=np.clip(.86+.23*wave+rng.normal(0,.17,len(x)),.46,1.33)
    delta=(raw-current+tail*(scale-1.)[:,None,None,None])*follow[:,None,None,None]+curl
    delta[:,0]=0.
    key=obj.shape_key_add(name='Swept locks • overlapping tufts',from_mix=False)
    key.data.foreach_set('co',(raw+delta).astype('f').ravel())
    key.value=1.
    return int((follow>.5).sum())


def prepare(sc):
    return {o.name:[get_xyz(k.data).reshape(-1,4,2,3) for k in o.data.shape_keys.key_blocks]
            for o in sc.objects if o.name.endswith('loose hairs and fur')}


def restore(sc,original):
    result={}
    for name,src in original.items():
        obj=sc.objects[name]
        i='ABC'.index(name.split(' ')[1])
        root=src[0][:,0].mean(axis=1)
        restore=cover(root,i)
        rng=np.random.default_rng(221+i)
        amount=(restore*rng.uniform(.44,1.16,len(restore)))[:,None,None,None]
        for key,q in zip(obj.data.shape_keys.key_blocks,src):
            p=get_xyz(key.data).reshape(q.shape)
            key.data.foreach_set('co',(p+(q-p)*amount).astype('f').ravel())
        result[name]=int((restore>.35).sum())
    return result


def install(sc,original):
    import olecranon
    bodies=[b for _,_,b,_ in grip.actors(sc)]
    return dict(hunters=[separate(b,i) for i,b in enumerate(bodies)],bounce=olecranon.meadow(sc,bodies+[sc.objects[n] for n in original]),
                shoulder=restore(sc,original),ankle=cuff(sc.objects['Ankle wool']),locks=guard_layer(sc))
