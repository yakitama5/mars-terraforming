"""肘の外側に丸みを戻し、筋腹と骨先・風化した表皮を異なる光沢にする。"""
import numpy as np
import bpy
from mathutils import Vector
from blend_pair import blend_pair
from materials import Shader
from daylight import feed

def curve(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)

def joint(obj,points,edges,index):
    x,y,z=points.T
    d=abs(y)
    outer=curve((d-.102)/.029)*curve((.208-d)/.04)
    middle=curve((.083-abs(z-.641))/.038)
    arm=outer*middle*curve((.082-abs(x))/.041)
    mask=arm*curve((x+.014)/.042)
    # クッションを失いやすい屈曲部は皮膚を骨先に沿わせる。
    # 上腕から尺骨へ伸びる外側の稜線を指側へ絞り、中央の丸みは温存。
    bias=np.exp(-((z-.646)/.032)**2-((d-.147)/.032)**2)*mask
    crest=np.exp(-((z-.645)/.020)**2-((d-.141)/.021)**2-((x+.007)/.019)**2)*arm
    shift=np.c_[-.0041*bias,np.sign(y)*(.0126*bias-.0026*crest),-.0009*crest+.0007*bias]
    if index!=1:
        return .46*shift,arm,{}
    weights={}
    for side,sign in [('R',-1),('L',1)]:
        up,fore=[obj.vertex_groups[side+'_'+j]for j in ('Upperarm','Forearm')]
        ab=np.zeros((len(points),2),'f')
        lookup={up.index:0,fore.index:1}
        around=(d>.072)&(sign*y>0)&(d<.238)&(np.abs(z-.641)<.116)
        for i in np.flatnonzero(around):
            for g in obj.data.vertices[int(i)].groups:
                if g.group in lookup:ab[i,lookup[g.group]]=g.weight
        a,b=ab.T
        both=a+b
        influence=(sign*y>0)*arm*curve((both-.82)/.14)
        s,t=blend_pair(points,edges,a,b,influence,steps=19)
        delta=np.abs(s-a)
        ids=np.flatnonzero(delta>1.e-7)
        assert np.max(np.abs(s+t-both))<1.e-6
        assert not np.any(d[ids]>.21)
        for k,vals in [(up,s),(fore,t)]:
            for i in ids:k.add([int(i)],float(vals[i]),'REPLACE')
        weights[side]=dict(affected=len(ids),max=float(np.max(delta)),avg=float(delta[ids].mean()))
    return shift,arm,weights

def pores(s,bs):
    mask=s.node('Attribute',attribute_name='Elbow only').outputs['Fac']
    tex=s.node('TexCoord').outputs['Generated']
    along=s.vec('MULTIPLY',tex,(1.5,1.24,.77))
    dust=s.range(s.noise(along,27,5,.71,.42),.292,.698)
    scales=s.noise(s.vec('MULTIPLY',tex,(1.37,1.71,.64)),157,3,.66,.23)
    fold=s.range(s.noise(s.vec('MULTIPLY',tex,(.57,1.2,2.8)),61,2,.47,.19),.60,.77)
    pigment=s.mix(dust,(.58,.46,.4),(1.11,.943,.78))
    pigment=s.vec('MULTIPLY',pigment,s.mix(fold,(1.,1.,1.),(.672,.575,.543)))
    tint=s.mix(mask,feed(bs,'Base Color'),s.vec('MULTIPLY',feed(bs,'Base Color'),pigment))
    bump=s.set(s.node('Bump'),Normal=feed(bs,'Normal'),Strength=s.mul(.48,mask),
               Height=s.add(scales,s.mul(-.69,fold)),Distance=.00069)
    s.set(bs,Base_Color=tint,Normal=bump.outputs['Normal'],
          Specular_IOR_Level=s.mix(mask,feed(bs,'Specular IOR Level'),s.range(scales,.22,.8,.079,.131)),
          Roughness=s.mix(mask,feed(bs,'Roughness'),s.range(dust,.11,.87,.711,.85)))

def meadow(sc,models):
    # 地表から斜めに回る拡散光。空とマンモスに二重に返さない。
    data=bpy.data.lights.new('Hunt | sunlit straw',type='SUN')
    data.color=(1.,.794,.589)
    data.angle=1.05
    data.energy=2.48
    lamp=bpy.data.objects.new(data.name,data)
    sc.collection.objects.link(lamp)
    lamp.rotation_euler=Vector((-.694,.78,.327)).to_track_quat('-Z','Y').to_euler()
    lamp.visible_glossy=False
    targets=bpy.data.collections.new('Hunt | cloth and men')
    for obj in models:targets.objects.link(obj)
    lamp.light_linking.receiver_collection=targets
    return dict(angle=data.angle,power=data.energy,color=list(data.color),receivers=[o.name for o in targets.objects])
