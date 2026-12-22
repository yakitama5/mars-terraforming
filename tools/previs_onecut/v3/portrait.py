"""v40 の髪の領域に短い表層毛を沿わせる。肌、布、髪の光沢を分離する。"""
import numpy as np
import bpy
from materials import Shader,material
from designer_source import BODY,RIG


def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-8)


def touchup(m):
    s=Shader(m.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    def source(key):
        return p.inputs[key].links[0].from_socket
    tangent=s.node('Attribute',attribute_name='S04_HairZone').outputs['Fac']
    hair=s.range(tangent,.3,.96)
    face=s.mul(5.,source('Subsurface Weight'))
    xyz=s.node('TexCoord').outputs['Generated']
    u=s.vec('MULTIPLY',xyz,(.35,.186,1.))
    grain=s.noise(u,464.,5,.7,.4)
    warm=s.noise(u,87.,5,.71)
    var=s.noise(u,228.,3,.58)
    edge=s.range(grain,.24,.79,-.07,.07)
    rough=s.add(source('Roughness'),s.add(edge,s.add(s.mul(face,.109),s.mul(hair,.108))))
    bump=s.node('Bump')
    s.set(bump,Strength=s.add(.156,s.mul(face,.22)),Distance=.00032,
             Height=s.add(s.mul(grain,.66),s.mul(var,.34)),Normal=source('Normal'))
    skin=s.mix(warm,(.704,.795,.837),(.93,.863,.837))
    shade=s.mix(face,(1.,1.,1.),skin)
    shade=s.mix(hair,shade,(.54,.464,.40))
    tone=s.vec('MULTIPLY',source('Base Color'),shade)
    # 8K原画に既にある瞳孔・窓の反射を保つ。角膜と眼球の二重の強い鏡面を防ぐ。
    eye=source('Coat Weight')
    iris=s.node('BrightContrast',tone,-.019,.128).outputs[0]
    tone=s.mix(eye,tone,iris)
    # 角膜にだけ光源を映す。虹彩の層に余分な鏡面反射があると
    # 横顔を振った一瞬に三つのハイライトが重なって瞳が消える。
    p.inputs['Coat Weight'].default_value=0.
    for link in list(p.inputs['Coat Weight'].links):
        s.tree.links.remove(link)
    film=bpy.data.materials.get('Mat_S04_CorneaFilm')
    wet=next(n for n in film.node_tree.nodes if n.type=='BSDF_GLOSSY')
    wet.inputs['Roughness'].default_value=.136
    wet.inputs['Color'].default_value=(.236,.271,.31,1.)
    spec=s.mul(source('Specular IOR Level'),s.add(.696,s.mul(eye,-.679)))
    s.set(p,Base_Color=tone,Normal=bump.outputs[0],Roughness=rough,
          Specular_IOR_Level=spec,
          Sheen_Weight=s.mul(source('Sheen Weight'),.69),Subsurface_Scale=.006)


def groom(sc):
    body=sc.objects[BODY]
    touchup(body.active_material)
    mesh=body.data
    mesh.calc_loop_triangles()
    rng=np.random.default_rng(398)
    raw=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',raw.ravel())
    tri=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',tri.ravel())
    zone=np.empty(len(raw),'f')
    mesh.attributes['S04_HairZone'].data.foreach_get('value',zone)
    tri=tri[(zone[tri].min(axis=1)>.94)&(raw[tri,2].min(axis=1)>.773)]
    verts=raw[tri]
    perpendicular=np.cross(verts[:,1]-verts[:,0],verts[:,2]-verts[:,0])
    size=np.linalg.norm(perpendicular.astype(float),axis=1)
    total=54900
    ix=rng.choice(len(tri),total,p=size/size.sum())
    n=unit(perpendicular[ix])
    roots=(verts[ix]*rng.dirichlet((1,1,1),total)[:,:,None]).sum(axis=1)
    x,y,z=roots.T
    # もみ上げから頭頂の分け目へ。外周の毛は短く、うなじへ行くほど下へ梳く。
    upper=np.clip((z-.858)/.045,0.,1.)
    t=np.column_stack((-.46*upper+.29*np.sin(180*z+30*y),1.-.55*y,
                       -.8-.63*np.tanh(y*21)+.33*np.cos(138*x+65*z)))
    t+=rng.normal(0,.19,t.shape)
    tangent=unit(t-np.sum(n*t,axis=1)[:,None]*n)
    across=unit(np.cross(n,tangent))
    u=np.array([0.,.22,.51,.78,1.])[None,:,None]
    fine=rng.random(total)>.943
    length=rng.uniform(.0048,.0114,total)[:,None,None]*(1.+.61*fine[:,None,None])
    delta=rng.uniform(.00041,.0012,total)*(1.+1.84*fine)
    ridge=(delta[:,None,None]*np.sin(u*np.pi*.877)-.00024-u*u*.00027)
    curl=rng.normal(0,.00032,(total,1,1))*np.sin(np.pi*u)
    center=roots[:,None,:]+length*tangent[:,None,:]*u+n[:,None,:]*ridge+across[:,None,:]*curl
    width=rng.uniform(.000041,.000097,(total,1,1))*(1.04-u**1.64)
    side=unit(across+n*rng.uniform(-.88,.88,(total,1)))[:,None,:]*width
    points=np.stack((center-side,center+side),axis=2).reshape(-1,3).astype('f')
    base=np.arange(len(points)).reshape(total,10)[:,:8:2].ravel()
    poly=np.column_stack((base,base+1,base+3,base+2)).astype('i')
    data=bpy.data.meshes.new('Combed hair')
    data.vertices.add(len(points))
    data.vertices.foreach_set('co',points.ravel())
    data.loops.add(poly.size)
    data.loops.foreach_set('vertex_index',poly.ravel())
    data.polygons.add(len(poly))
    data.polygons.foreach_set('loop_start',np.arange(0,poly.size,4,dtype='i'))
    pigment=data.attributes.new('pigment','FLOAT','POINT')
    value=rng.beta(1.5,5.,total)+rng.uniform(.14,.42,total)*fine
    pigment.data.foreach_set('value',np.repeat(value.astype('f'),10))
    data.update()
    mat,s,out=material('Salt in the temples')
    shaft=s.node('BsdfPrincipled')
    fleck=s.node('Attribute',attribute_name='pigment').outputs['Fac']
    tone=s.mix(fleck,(.022,.012,.007),(.202,.157,.105))
    s.set(shaft,Base_Color=tone,Specular_IOR_Level=.30,Sheen_Weight=.19,Roughness=.485)
    s.out(out,'Surface',shaft.outputs[0])
    data.materials.append(mat)
    obj=bpy.data.objects.new('Brushed hair',data)
    obj.parent=body
    sc.collection.objects.link(obj)
    obj.vertex_groups.new(name='Head').add(range(len(points)),1.,'REPLACE')
    mod=obj.modifiers.new('Skull','ARMATURE')
    mod.object=sc.objects[RIG]
    obj.visible_diffuse=False
    return obj
