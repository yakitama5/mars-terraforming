"""眉の植毛。既存の顔料と受光を残し、毛と毛根の凹凸だけに新しい流れを与える。"""
import numpy as np
from designer_source import BODY
from materials import Shader
from workshop import drive
from brow82 import arch

def install(shot):
    body=shot.sc.objects[BODY]
    s=Shader(body.active_material.node_tree)
    fields={}
    for name in ('Portrait local masks','P66 local masks'):
        image,={n.image for n in s.tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith(name)}
        w,h=image.size
        data=np.empty((h,w,4),'f')
        image.pixels.foreach_get(data.ravel())
        fields[name]=(image,data)
    skin,pigment=[d[1] for d in fields.values()]
    assert skin.shape==(960,900,4) and pigment.shape==(1000,900,4)
    patch=np.s_[360:530,80:800]
    a=arch.strands()
    hair,area,bed=a[:,:,:3].transpose(2,0,1)
    kernel=np.maximum(np.sqrt(np.clip(bed,0.,1.)),np.minimum(1.,hair*3.))
    # 眉の周りは元の肌。これまでの束は新しい毛に置換し、肌自体は持ち上げない。
    skin[patch][:,:,0]=hair*.87
    skin[patch][:,:,1]=np.clip(.69*kernel+.28*bed,0.,1.)
    pigment[patch][:,:,:2]*=0.
    for item,data in fields.values():
        item.pixels.foreach_set(data.ravel())
        item.update()
    # 細い毛を、支給テクスチャ・骨格による陰影の上に重ねる。
    nodes=s.tree.nodes
    raw,=[n for n in nodes if n.type=='TEX_IMAGE' and n.image==fields['Portrait local masks'][0]]
    color=s.node('SeparateXYZ',raw.outputs[0]).outputs
    face=s.range(s.node('Attribute',attribute_name='Portrait head').outputs['Fac'],.55,.98)
    mask=s.mul(face,s.mul(.48,s.range(color[0],.007,.34)))
    p=nodes['Principled BSDF']
    before=drive(p,'Base Color')
    s.set(p,Base_Color=s.mix(mask,before,(.26,.245,.226),op='MULTIPLY'))
    s.tree.update_tag()
    assert all(link.is_valid for link in s.tree.links)
    print('VERIFIED roots',int((hair>.25).sum()),flush=True)
