"""極小の三角形が回転しても根を引き抜かないよう、耳面の広い4点で毛流を支える。"""
import numpy as np
import bpy
from underfur import step
from mathutils.kdtree import KDTree
from materials import Shader

def reference(skin,pts,ids):
    x,y,z=pts.T
    good=np.flatnonzero((x>.123)&(x<.338)&(z>.455)&(z<.720)&(y<.02))
    tree=KDTree(len(good))
    for i in good:tree.insert(pts[i],int(i))
    tree.balance()
    normals=np.empty_like(pts)
    skin.data.vertices.foreach_get('normal',normals.ravel())
    # 近傍の面から基準法線を求め、補助点の方位と符号を決める。
    near=np.array([[i for _,i,_ in tree.find_n(p,12)] for p in pts[ids]])
    def unit(a):return a/np.maximum(1.e-8,np.linalg.norm(a,axis=1,keepdims=True))
    normal=unit(normals[near].mean(1))
    primary=np.eye(3)[np.abs(normal).argmin(1)]
    u=unit(np.cross(normal,primary))
    v=unit(np.cross(normal,u))
    rows=[]
    for direction in [u,-u,v,-v]:
        rows.append(np.array([tree.find(q)[1] for q in pts[ids]+.0085*direction]))
    a,b,c,d=pts[rows]
    n=np.cross(a-b,c-d)
    keep=(np.sum(unit(n)*normal,axis=1)>.91)&(np.linalg.norm(n,axis=1)>.00016)
    keep&=np.sum(unit(n)*normals[ids],axis=1)>.64
    return keep,np.array(rows)[:,keep]

def attach(obj,body,rows):
    tree=bpy.data.node_groups.new('Ear planes','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    node=tree.nodes.new
    link=tree.links.new
    source=node('GeometryNodeObjectInfo')
    source.inputs['Object'].default_value=body
    source.transform_space='RELATIVE'
    def attr(name,dtype):
        q=node('GeometryNodeInputNamedAttribute')
        q.data_type=dtype
        q.inputs['Name'].default_value=name
        return q.outputs['Attribute']
    def read(key):
        sample=node('GeometryNodeSampleIndex')
        sample.domain='POINT'
        sample.data_type='FLOAT_VECTOR'
        link(source.outputs['Geometry'],sample.inputs['Geometry'])
        link(attr(key,'INT'),sample.inputs['Index'])
        link(node('GeometryNodeInputPosition').outputs[0],sample.inputs['Value'])
        return sample.outputs['Value']
    s=Shader(tree)
    point=read('Root vertex')
    for label,indices in zip('ABCD',rows):
        obj.data.attributes.new('Ear '+label,'INT','POINT').data.foreach_set('value',np.repeat(indices,10).astype('i'))
    h=s.vec('SUBTRACT',read('Ear A'),read('Ear B'))
    v=s.vec('SUBTRACT',read('Ear C'),read('Ear D'))
    cross=s.vec('CROSS_PRODUCT',h,v)
    norm=node('ShaderNodeVectorMath')
    norm.operation='NORMALIZE'
    link(cross,norm.inputs[0])
    normal=norm.outputs['Vector']
    path=attr('Path','FLOAT_VECTOR')
    restore=s.add(1.,s.mul(-1.,attr('Free tips','FLOAT')))
    slide=s.vec('SUBTRACT',path,s.scale(normal,s.mul(restore,s.vec('DOT_PRODUCT',path,normal))))
    wave=s.value('Ear pendulum',0.)
    for f in range(490,763,2):
        wave.default_value=.71*np.sin((f-504)*.412)+.29*np.cos((f-498)*.693)
        wave.keyframe_insert('default_value',frame=f)
    slide=s.plus(slide,s.scale(attr('Ear sway','FLOAT_VECTOR'),wave))
    new=node('GeometryNodeSetPosition')
    link(node('NodeGroupInput').outputs[0],new.inputs['Geometry'])
    link(point,new.inputs['Position'])
    link(s.plus(slide,s.scale(normal,attr('Rise','FLOAT'))),new.inputs['Offset'])
    link(new.outputs[0],node('NodeGroupOutput').inputs[0])
    obj.modifiers.new('Anchored ear planes','NODES').node_group=tree

def fringe(xyz,ids,path,lateral,rise,shade,t,rng):
    # 耳介の外縁に沿った細い後れ毛。密な絨毛を寝かせ、弧の頂部と谷をずらす。
    points=xyz[ids]
    gain=np.zeros(len(ids))
    sway=np.zeros_like(path)
    x,y,z=points.T
    short=step((x-.212)/.034)*step((-y-.053)/.023)*step((.627-z)/.023)
    scale=1.-.59*short
    path*=scale[:,None,None]
    rise[:]=(rise+.00014)*scale[:,None]-.00014
    # クッション状の短毛にも、数本の陰と淡い逆光が交互に見える起伏を残す。
    layer=np.cos(326*z+74*x+1.04*np.sin(151*y))+.42*np.sin(571*z+86*x)
    shade+=(-.055+.134*layer[:,None])*short[:,None]
    rise[:]+=(rise+.00014)*(.31*layer[:,None]*short[:,None])
    # 生え際、条数、垂下長、弧のふくらみ、後流の位相差。耳の局所座標のみ使用。
    wisps=[
        ((.281,-.080,.608), 5,.021,.008, .3),
        ((.277,-.094,.594),10,.033,.016,-.7),
        ((.267,-.100,.580), 6,.025,.012, .9),
        ((.265,-.104,.573), 9,.032,.0175, .4),
        ((.259,-.105,.559),11,.038,.019,-.5),
        ((.261,-.104,.547), 5,.025,.010,-.8),
        ((.260,-.101,.540), 9,.029,.015, .7),
        ((.256,-.097,.532), 4,.021,.006, .5)]
    sizes=[]
    for center,n,fall,bow,phase in wisps:
        d=np.linalg.norm((points-center)/[.012,.006,.004],axis=1)
        d[gain>0]=np.inf
        sel=np.argsort(d,kind='stable')[:n]
        sizes.append(n)
        gain[sel]=1.
        length=fall*rng.uniform(.77,1.22,(n,1,1))
        height=bow*rng.uniform(.73,1.14,(n,1,1))
        lag=rng.uniform(.11,.28,(n,1,1))
        # 根元で少し浮き、毛先へ向けて重力と後流に戻る。束を一点に絞らない。
        bend=height*(.81*np.sin(t*2.22)**1.4+.26*t)
        drift=length*lag*(.35*t+.65*t*t)
        drop=length*t
        path[sel]=np.concatenate([.14*bend-drift,-bend,-drop],axis=2)
        # 面を前向きにそろえず、毛ごとに断面をねじる。
        half=rng.uniform(.00047,.00086,(n,1,1))*(1-.97*t**1.42)
        theta=rng.uniform(-.57,.86,(n,1,1))+.46*t*phase
        span=np.concatenate([np.sin(theta),-np.cos(theta),.17*np.ones_like(theta)],axis=2)
        lateral[sel]=half*span
        sway[sel]=(phase*t*t)*np.array([-.0015,.0019,-.00048])
        rise[sel]=-.00014*(1-t[0,:,0])
        shade[sel]=.13+.64*t[0,:,0]+rng.normal(0.,.137,(n,1))
    return np.repeat(gain,10),np.repeat(sway.reshape(-1,3),2,axis=0),sizes

def lift(obj,raw,mask):
    # 後ろに蹴る腿が下の革を押す。留め元は維持し、内側から外へ折り返す。
    from footing import get_xyz
    x,y,z=raw.T*1000
    weight=mask*step((522-z)/71)*step((z-430)/21)*np.exp(-((x-1.)/36.)**2)
    # 内側の極細な面を開かないよう三角形の上で折り返しの変位をほぼ一次にする。
    import grip
    tri=grip.faces(obj)
    tri=tri[(weight[tri]>0).any(1)]
    idx,back=np.unique(tri,return_inverse=True)
    q,inv=np.unique(raw[idx],axis=0,return_inverse=True)
    inv=inv.ravel()
    t=inv[back].reshape(-1,3)
    u=np.zeros(len(q))
    u[inv]=weight[idx]
    def normal(p):
        a,b,c=p[t].transpose(1,0,2)
        v=np.cross(b-a,c-a)
        return v/np.maximum(1.e-14,np.linalg.norm(v,axis=1,keepdims=True))
    previous=normal(q)
    base=q.astype(float).copy()
    base[inv]=get_xyz(obj.data.vertices)[idx]
    sweep=np.array([-.0028,-.010,.0048])
    for _ in range(5):
        for face in t[(normal(base+u[:,None]*sweep)*previous).sum(1)<.35]:
            k=np.linalg.norm(q[face]-q[np.roll(face,-1)],axis=1).argmax()
            a,b,c=np.roll(face,-k)
            edge=q[b]-q[a]
            k=np.clip((q[c]-q[a])@edge/max(edge@edge,1.e-18),0.,1.)
            u[c]=(1-k)*u[a]+k*u[b]
    weight[idx]=u[inv]
    bend=sweep*weight[:,None]
    if not obj.data.shape_keys:obj.shape_key_add(name='Rest',from_mix=False)
    base=get_xyz(obj.data.shape_keys.key_blocks[0].data)
    k=obj.shape_key_add(name='Rolling hem over right thigh',from_mix=False)
    k.data.foreach_set('co',(base+bend).astype('f').ravel())
    driver=k.driver_add('value').driver
    var=driver.variables.new()
    var.name='advance'
    var.type='SINGLE_PROP'
    var.targets[0].id=obj.parent
    var.targets[0].data_path='pose.bones["R_Thigh"].matrix[1][0]'
    driver.expression='0.5-0.5*cos(3.14159265*max(0,min(1,(0.13-advance)/0.7)))'
    return dict(tip_mm=float(np.linalg.norm(bend,axis=1).max()*1822.72),anchors=int(np.count_nonzero(weight)))

def comb(sc):
    # 前足の内側、付け根から横向きに浮く長毛を、低い産毛に沿って垂らす。
    from underfur import COVER,scalar
    from footing import get_xyz
    obj=sc.objects[COVER]
    mesh=obj.data
    ids=np.empty(len(mesh.vertices),'i')
    mesh.attributes['Root vertex'].data.foreach_get('value',ids)
    x,y,z=get_xyz(obj.parent.data.vertices)[ids[::10]].T
    path=np.empty((len(ids),3),'f')
    mesh.attributes['Path'].data.foreach_get('vector',path.ravel())
    bends=path.reshape(-1,5,2,3)
    old=bends.mean(2)
    lift=scalar(mesh,'Rise').reshape(-1,5,2)
    fringe=step((.038-abs(x-.109))/.02)*step((.024-abs(y+.051))/.016)*step((.214-z)/.024)*step((z-.073)/.016)
    strength=fringe*step((old[:,-1,1]-.007)/.017)
    t=np.array([0.,.23,.50,.77,1.])[None,:,None]
    curl=np.sin(x*424+y*87+z*164)
    sweep=np.column_stack([-.003+.002*curl,.009+.0015*curl,-.019+.003*curl])
    target=t*sweep[:,None,:]
    bends+=((target-old)*strength[:,None,None])[:,:,None,:]
    lift[:,1:]=-.00022+(lift[:,1:]+.00022)*(1-.62*strength[:,None,None])
    mesh.attributes['Path'].data.foreach_set('vector',path.ravel())
    scalar(mesh,'Rise',lift)
    mesh.update()
    return dict(groomed=int((strength>.01).sum()),full=int((strength>.99).sum()))
