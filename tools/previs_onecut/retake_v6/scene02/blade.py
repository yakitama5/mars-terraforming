"""I01l 株ごとの乾燥・厚み・透過と逆光の穂の接続。全時刻で同じ葉を使う。"""
from pathlib import Path
import json,hashlib
import numpy as np
import bpy
from footing import get_xyz

OUT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02/blade01'
BANK='Tall oat grass • field layer at the bend '
SLOTS=['Field pigment','Blade parameters']
START=np.array([294,538,782,1026])

def put(mesh,name,values):
    att=mesh.attributes.new(name,'FLOAT_VECTOR','POINT')
    att.data.foreach_set('vector',values.astype('f').ravel())

def shader(original,plume):
    # 材質のコピーにのみ節点を追加する。人物・主穂への間接光には原板のシェーダを残す。
    mat=original.copy()
    mat.name=('Bank rachis' if plume else 'Dry margin')+' • '+original.name
    tree=mat.node_tree
    output=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    prior=output.inputs[0].links[0].from_socket
    def node(kind):
        return tree.nodes.new('ShaderNode'+kind)
    def link(n,k,value):
        if isinstance(value,bpy.types.NodeSocket):tree.links.new(value,n.inputs[k])
        else:n.inputs[k].default_value=value
    def calc(op,a,b):
        n=node('Math')
        n.operation=op
        link(n,0,a);link(n,1,b)
        return n.outputs[0]
    def add(a,b):return calc('ADD',a,b)
    def mul(a,b):return calc('MULTIPLY',a,b)
    def mix(f,a,b):
        n=node('MixShader')
        for i,v in enumerate([f,a,b]):link(n,i,v)
        return n.outputs[0]
    def scale(col,val):
        n=node('VectorMath');n.operation='SCALE'
        link(n,0,col);link(n,'Scale',val)
        return n.outputs[0]
    def attr(label):
        n=node('Attribute')
        n.attribute_name=label
        return n.outputs['Vector']
    rgb=attr(SLOTS[0])
    uv=node('SeparateXYZ')
    link(uv,0,attr(SLOTS[1]))
    x,thickness,dry=uv.outputs
    # 中肋と両縁。面の左右に広がる乾きと厚みは頂点補間に追従する。
    radius=calc('ABSOLUTE',x,0.)
    edge=calc('POWER',radius,3.)
    vein=calc('MAXIMUM',add(1.,mul(radius,-7.)),0.)
    relief=add(mul(edge,-.48),mul(vein,.24))
    bump=node('Bump')
    link(bump,'Strength',.38 if plume else .55)
    link(bump,'Distance',.00072 if plume else .00125)
    link(bump,'Height',relief)
    geom=node('NewGeometry')
    back=geom.outputs['Backfacing']
    gain=add(add(1.,mul(vein,.16)),add(mul(edge,-.28),mul(back,-.12)))
    p=node('BsdfPrincipled')
    link(p,'Base Color',scale(rgb,gain))
    link(p,'Roughness',add(.55,mul(.27,dry)))
    link(p,'Specular IOR Level',.19)
    link(p,'Sheen Weight',.06)
    link(p,'Normal',bump.outputs[0])
    trans=node('BsdfTranslucent')
    link(trans,'Color',scale(rgb,add(1.12,mul(thickness,-.22))))
    link(trans,'Normal',bump.outputs[0])
    factor=add(add(.67,mul(-.43,thickness)),add(mul(.09,edge),mul(.055,back)))
    leaf=mix(factor,p.outputs[0],trans.outputs[0])
    link(output,0,mix(node('LightPath').outputs['Is Camera Ray'],prior,leaf))
    return mat

def prepare(sc,name,steps,group,ids,mats):
    ob=sc.objects[name]
    mesh=ob.data
    blades=len(mesh.vertices)//(2*(steps+1))
    assert len(mesh.polygons)==steps*blades
    active=np.isin(np.arange(blades)//group,ids)
    poly=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get('material_index',poly)
    assert np.all(poly.reshape(-1,steps)==poly[::steps,None])
    rng=np.random.default_rng(178+steps)
    count=(blades+group-1)//group
    # 株ごとの色の近さを保ち、同じ根の新葉と枯れた葉を分ける。
    maturity=np.repeat(rng.beta(2.0,1.7,count),group)[:blades]
    palette=np.array([.36,.22,-.31,-.14])[poly[::steps]]
    age=np.clip(maturity+palette+rng.normal(0,.16,blades),0.,1.)[:,None]
    t=np.linspace(0.,1.,steps+1)[None,:]
    t=np.repeat(t,2,1)
    dry=np.clip(.79*age+.57*t**2-.15,0.,1.)
    thick=np.clip(.85-.42*dry-.24*t+rng.normal(0,.074,(blades,1)),.08,.96)
    green=(1-dry[...,None])*[.127,.202,.048]
    straw=dry[...,None]*[.482,.257,.079]
    sun=np.clip((.44+.64*t)*rng.uniform(.80,1.23,(blades,1)),.29,1.22)
    color=((green+straw)*.76+np.array([.066,.057,.019]))*sun[...,None]
    color+=np.maximum(0.,t-.65)[...,None]*np.array([.32,.32,.24])
    # 横断面は葉の両縁を -1,+1 とする。面に沿う細脈は風でずれない。
    params=np.stack((np.broadcast_to(np.tile([-1.,1.],steps+1),dry.shape),thick,dry),2)
    for label,data in zip(SLOTS,[color,params]):put(mesh,label,data)
    base=len(mesh.materials)
    for material in list(mesh.materials):
        if material.name not in mats:mats[material.name]=shader(material,False)
        mesh.materials.append(mats[material.name])
    sel=np.repeat(active,steps)
    poly[sel]+=base
    mesh.polygons.foreach_set('material_index',poly)
    smooth=np.empty(len(poly),bool)
    mesh.polygons.foreach_get('use_smooth',smooth)
    smooth[sel]=True
    mesh.polygons.foreach_set('use_smooth',smooth)
    mesh.update()
    return dict(clumps=len(ids),blades=int(active.sum()),faces=int(sel.sum()),total=blades,
                dry=np.percentile(dry[active],[10,50,90]).tolist(),thickness=np.percentile(thick[active],[10,50,90]).tolist())

def attach(p,side):
    # 5断面の茎へ枝の根を戻す。直線補間で同じ面上に載せ、籾・芒の向きと長さを保つ。
    moved=p.copy()
    pigment=np.zeros_like(p)
    params=np.zeros_like(p)
    for j,k in enumerate(START):
        core=p[k:k+10].reshape(-1,2,3).mean(1)
        heading=(core[-1]-core[0])
        heading/=np.linalg.norm(heading)
        lat=side-np.dot(side,heading)*heading
        lat/=np.linalg.norm(lat)
        radius=np.array([.0045,.0041,.0037,.0033,.00235])*(1-.033*j)
        moved[k:k+10:2]=core-radius[:,None]*lat
        moved[k+1:k+10:2]=core+radius[:,None]*lat
        z=np.repeat([0.,.29,.58,.8,1.],2)
        pigment[k:k+10]=np.array([.15,.101,.031])+z[:,None]*[.27,.212,.074]
        params[k:k+10]=np.stack([np.tile([-1,1],5),.91-.32*z,.26+.49*z],1)
        for b in range(26):
            idx=k+10+9*b
            v=p[idx:idx+9]
            h=v[0,2]
            end=int(np.searchsorted(core[:,2],h))
            a,c=core[end-1:end+1]
            q=a+(h-a[2])/(c[2]-a[2])*(c-a)
            points=moved[idx:idx+9]
            points+=q-v[0]
            # 籾の両縁を絞り、芒の起点は籾の内側に保つ。
            width=.57+.20*(.5+.5*np.sin(.37*idx))
            for lo,hi in ((1,2),(4,5),(6,7)):
                mid=.5*(points[lo]+points[hi])
                points[[lo,hi]]=mid+(points[[lo,hi]]-mid)*width
            t=(b//2)/13
            tint=.72+.28*(.5+.5*np.sin(idx*.62))+.18*t
            pigment[idx:idx+9]=np.array([.49,.309,.108])*tint
            pigment[idx+4:idx+9]*=1.12
            params[idx:idx+9]=[0.,.53+.13*t,.73+.22*t]
            params[idx:idx+9,0]=[0,-1,1,0,-1,1,-1,1,0]
    return moved,pigment,params

def bank(sc):
    # 全株で共通する方位を固定。カメラやコマ番号では回さない。
    sunward=np.array([.926,-.378,0.])
    mat=None
    affected=[]
    for ob in sc.objects:
        if not ob.name.startswith(BANK):continue
        mesh=ob.data
        assert not mesh.shape_keys and len(mesh.vertices)==1270
        if mesh.users>1:mesh=ob.data=mesh.copy()
        p,colors,params=attach(get_xyz(mesh.vertices).astype('d'),np.array(ob.matrix_world)[:3,:3].T@sunward)
        mesh.vertices.foreach_set('co',p.astype('f').ravel())
        for name,values in zip(SLOTS,[colors,params]):put(mesh,name,values)
        if not mat:mat=shader(mesh.materials[4],True)
        mesh.materials[4]=mat
        mesh.update()
        affected.append(ob.name)
    assert len(affected)==17
    return affected

def apply(sc):
    path=OUT/'clumps.json'
    targets=json.loads(path.read_text())
    mats={}
    report={}
    for i,steps,n in ((0,6,12),(1,5,10)):
        label=f'Steppe {i}'
        report[label]=prepare(sc,label,steps,n,targets[label],mats)
    report['bank']=bank(sc)
    report['clumps_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    return report
