"""I02c。腕の肌だけを衣装の色・法線から切り離し、肩・腰・足首の毛流れを分ける。"""
import numpy as np
import grip
from footing import FUR
from materials import Shader
from daylight import feed


def arm_surface(mat):
    # 指先と掌は既存の皮膚。肘と上腕では衣装のUV色・毛の法線を同じウェイトで外す。
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    s=Shader(mat.node_tree)
    v=s.node('TexCoord').outputs['Generated']
    arm=s.range(s.node('Attribute',attribute_name='Forearm exposure').outputs['Fac'],.26,.75)
    broken=s.noise(v,18,3,.57,.34)
    freckles=s.noise(v,155,3,.62,.21)
    grain=s.noise(v,362,3,.59,.25)
    skin=s.mix(s.range(broken,.27,.73),(.246,.109,.063),(.348,.182,.109))
    skin=s.vec('MULTIPLY',skin,s.mix(s.range(freckles,.24,.73),(.89,.884,.88),(1.09,1.08,1.07)))
    color=s.mix(arm,feed(bs,'Base Color'),skin)
    bump=s.node('Bump')
    s.set(bump,Strength=.16,Distance=.00058,Height=grain)
    normal=s.mix(arm,feed(bs,'Normal'),bump.outputs['Normal'])
    s.set(bs,Base_Color=color,Normal=normal)


def bands(root):
    x,y,z=root.T
    main=np.sin(85*x+78*y+12*z+1.1*np.sin(73*y-51*z))
    secondary=np.cos(174*x-127*y+56*z+.57*np.sin(79*y))
    return .67*main+.33*secondary


def shape(obj,n,seed):
    base=obj.data.shape_keys.key_blocks[0]
    count=len(base.data)//(n*2)
    buf=np.empty((count,n,2,3),'f')
    base.data.foreach_get('co',buf.ravel())
    p=buf.mean(axis=2)
    root=p[:,0]
    x,y,z=root.T
    wave=bands(root)
    rng=np.random.default_rng(seed)
    # 水平方向の流れを脚の周囲に沿わせる。左右の束と毛先だけの乱れを独立させる。
    front=np.where(x>=0,.111,-.302)
    radial=np.column_stack((x-front,y-np.sign(y)*.158))
    radial/=np.maximum(np.linalg.norm(radial,axis=1,keepdims=True),.0001)
    tangent=np.column_stack((radial[:,1],-radial[:,0],np.zeros(count)))
    tip=p[:,-1]-root
    length=np.linalg.norm(tip,axis=1)
    low=np.clip((.346-z)/.112,0,1)
    phase=np.linspace(0,1,n)[None,:,None,None]
    shuffle=rng.uniform(-.17,.17,count)
    tail=wave*.72+np.cos(72*z+31*y)*.29+shuffle
    side=(low*length*tail)[:,None]*tangent
    q=buf.copy()
    q+=side[:,None,None,:]*phase**1.52
    # 足首の毛束は長さをばらし、短い毛の間から皮膚を見せる。
    shorten=low*np.clip(.30+.45*wave+rng.uniform(-.18,.18,count),.0,.77)
    q[:]-=(p-root[:,None,:])[:,:,None,:]*shorten[:,None,None,None]
    q[:,:,:,2]+=low[:,None,None]*(.055*length)[:,None,None]*np.sin(np.pi*phase[:,:,:,0])
    # 背の段に沿う向きばかりを避け、胸と腰で流れを交差させる。
    high=np.clip((z-.37)/.19,0,1)*np.clip((.22-x)/.14,0,1)
    if n==5:
        out=np.column_stack((np.clip((x+.12)*3.2,-1,.28),y*4.5,np.clip((z-.51)*6,.0,.84)))
        out/=np.maximum(.1,np.linalg.norm(out,axis=1,keepdims=True))
        spread=.82 if seed==941 else .57
        lift=high*np.clip(.011+.008*tail+rng.uniform(-.006,.006,count),.001,.028)
        shift=out*lift[:,None]
        shift[:,1]+=(np.sign(y)*.007*(1+wave)+.021*tail)*high
        shift[:,0]-=.016*high*(1-wave)
        q+=spread*phase**1.08*shift[:,None,None,:]
        q[:,:,:,2]+=high[:,None,None]*phase[:,:,:,0]**1.4*(.011*wave-.006)[:,None,None]
    # 同じ毛根の位置を保持し、腕や顔に影響しない独立キーで追加。
    key=obj.shape_key_add(name='Uneven cover and ankle breaks',from_mix=False)
    key.data.foreach_set('co',q.ravel())
    key.value=1.
    assert np.max(abs(q[:,0]-buf[:,0]))<1.e-6
    return dict(seed=seed,locks=count,ankle=int((low>.45).sum()),back=int((high>.45).sum()),root_shift=0)


def wrinkles(mat):
    s=Shader(mat.node_tree)
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    v=s.node('TexCoord').outputs['Generated']
    z=s.node('SeparateXYZ',v).outputs['Z']
    low=s.range(z,.078,.214,1.,0.)
    r=s.noise(s.vec('MULTIPLY',v,(2.3,2.9,36.)),5.6,3,.55,.85)
    folds=s.range(r,.26,.71)
    wrinkle=s.node('Bump')
    s.set(wrinkle,Strength=s.mul(.62,low),Distance=.012,Height=folds,Normal=feed(bs,'Normal'))
    brown=s.vec('MULTIPLY',feed(bs,'Base Color'),s.mix(s.mul(low,s.range(r,.21,.71,1.,0.)),(1,1,1),(.51,.42,.375)))
    s.set(bs,Base_Color=brown,Normal=wrinkle.outputs[0])


def install(sc):
    for a,s,body,wood in grip.actors(sc):arm_surface(body.active_material)
    wrinkles(sc.objects[FUR].parent.active_material)
    records={}
    for n,k,seed in ((FUR,5,941),('Wool undercoat',5,977),('Ankle wool',4,995)):
        records[n]=shape(sc.objects[n],k,seed)
    return records
