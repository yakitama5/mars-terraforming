"""回転中も同じ皮膚点に残るように掌の座標で爪甲・皮膚溝を割り当てる。"""
import numpy as np
from materials import Shader
from daylight import feed
import grip


def polish(sc):
    import opposition
    opposition.resculpt(sc)
    _,_,body,_=list(grip.actors(sc))[1]
    surface=body.data
    count=len(surface.vertices)
    uv=np.empty((count,3),'f')
    surface.attributes['knuckle_coordinates'].data.foreach_get('vector',uv.ravel())
    x,y,z=(uv*1000).T
    def gate(q):return np.clip(q,0.,1.)
    def oval(u,v):
        r=(np.abs(u)**2.5+np.abs(v)**2.5)**.4
        return gate((1.07-r)/.23),gate(1-np.abs(r-1.10)/.24)
    # 親指は向かい合う指の輪郭に沿い、爪が人差し指に移らないよう側面で隔てる。
    plate,edge=oval((x+132-.39*(z-15))/9.1,(z-15)/7.8)
    gate0=gate((y-28)/4.2)*gate((z-3)/4)
    plate*=gate0
    edge*=gate0
    folds=gate(1-np.abs(x+134-1.4*np.sin(.37*z))/1.4)*gate((y-43)/5)*gate((8-z)/6)
    for dx,h in ((-223,-9),(-195,-7),(-164,-6),(-132,-10)):
        nail,margin=oval((x-dx+.12*(z-h))/6.3,(z-h)/7.)
        exposed=gate((y-24)/4.7)*gate((37-y)/4.5)
        plate=np.maximum(plate,nail*exposed)
        edge=np.maximum(edge,margin*exposed)
        arc=(x-dx-4)/11.
        crease=(z+21+.95*np.sin(x*.55)-2*arc**2)
        folds=np.maximum(folds,gate(1-np.abs(crease)/1.6)*gate((y-16)/6)*gate(2-2*abs(arc)))
    for name,mask in [('nails',plate),('Nail margin',edge),('Joint folds',folds)]:
        data=surface.attributes.get(name)
        if data is None:data=surface.attributes.new(name,'FLOAT','POINT')
        data.data.foreach_set('value',mask.astype('f'))
    mat=body.active_material
    s=Shader(mat.node_tree)
    bs=list(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')[1]
    def attr(name):return s.node('Attribute',attribute_name=name).outputs['Fac']
    nail,rim,fold=[attr(n) for n in ('nails','Nail margin','Joint folds')]
    tone=s.mix(s.add(s.mul(rim,.43),s.mul(fold,.29)),feed(bs,'Base Color'),(.124,.052,.031))
    tone=s.mix(nail,tone,(.438,.247,.159))
    relief=s.node('Bump')
    s.set(relief,Height=s.add(nail,s.add(s.mul(rim,-.58),s.mul(fold,-.43))),
        Distance=.00088,Strength=.68,Normal=feed(bs,'Normal'))
    rough=s.add(feed(bs,'Roughness'),s.mul(nail,-.24))
    s.set(bs,Base_Color=tone,Normal=relief.outputs['Normal'],Roughness=rough,
          Specular_IOR_Level=s.add(.214,s.mul(nail,.23)))
    return dict(nail_vertices=int((plate>.4).sum()),joint_vertices=int((folds>.2).sum()))
