"""既存の骨、毛根、風の形状キーを維持し、袖口と上毛の向き・密度を整える。"""
import numpy as np


def weights(obj,step):
    names=('Upperarm','Forearm','Hand','Elbow')
    groups={g.index for g in obj.vertex_groups if g.name.split('_')[-1].startswith(names)}
    items=obj.data.vertices
    return np.asarray([sum(g.weight for g in items[i].groups if g.group in groups) for i in range(0,len(items),step)],'f')


def arms(obj):
    mix=weights(obj,1)
    data=obj.data.attributes.new('Forearm exposure','FLOAT','POINT')
    data.data.foreach_set('value',mix)
    return int((mix>.5).sum())


def fibers(obj):
    # 脇や前腕の肌に乗る衣装の毛を根元まで刈る。顔・頭の自由な毛には触れない。
    rng=np.random.default_rng(9009)
    a=weights(obj,8)
    n=len(a)
    assert len(obj.data.vertices)==n*8
    exposed=np.clip((a-.08)/.34,0,1)
    groups={g.index for g in obj.vertex_groups if 'Head' in g.name or 'Neck' in g.name}
    roots=np.asarray([sum(g.weight for g in obj.data.vertices[8*i].groups if g.group in groups)for i in range(n)])
    keep=np.clip((roots-.25)/.64,0,1)
    length=(1-exposed)*(rng.uniform(.23,.65,n)*(1-keep)+keep)
    keys=obj.data.shape_keys.key_blocks
    for key in keys:
        p=np.empty((n,4,2,3),'f')
        key.data.foreach_get('co',p.ravel())
        root=p[:,:1].mean(axis=2,keepdims=True)
        p[:]=root+(p-root)*length[:,None,None,None]
        key.data.foreach_set('co',p.ravel())
    obj.data.update()
    return dict(count=n,arm_clipped=int((exposed>.9).sum()),head_unchanged=int((keep>.99).sum()))


def clump(obj,seed):
    rng=np.random.default_rng(seed)
    # ガードヘアは1束につき5断面。下毛・上毛の位相を変え、背と尻で毛先が同じ面に沿わないように。
    base=obj.data.shape_keys.key_blocks[0]
    n=len(base.data)//10
    p=np.empty((n,5,2,3),'f')
    base.data.foreach_get('co',p.ravel())
    center=p.mean(axis=2)
    roots=center[:,0]
    x,y,z=roots.T
    wave=np.sin(107*x+56*y+np.sin(28*z))+np.cos(93*y+27*z+np.cos(47*x))
    level=np.clip((z-.34)/.16,0,1)
    rear=np.clip((.28-x)/.18,0,1)
    amount=level*rear
    slide=.008*wave+.003*rng.normal(size=n)
    out=np.column_stack([-.68+np.clip(x*.65,-.37,.34),np.clip(y*3.,-.88,.88),np.clip((z-.38)*2.8,.12,.93)])
    out/=np.linalg.norm(out,axis=1)[:,None]
    curve=np.array([0,.4,.87,1,.79])[None,:,None,None]
    lift=(.005+.006*rng.random(n)+.0025*wave)*amount
    scale=1. if seed==421 else .81
    q=p.copy()
    q+=scale*curve*(lift[:,None]*out)[:,None,None,:]
    q[:,:,:,1]+=np.linspace(0,1,5)[None,:,None]**1.5*(slide*amount)[:,None,None]
    q+=(p-center[:,:,None,:])*amount[:,None,None,None]*(1.38 if seed==421 else 1.21)
    key=obj.shape_key_add(name='Raised winter locks',from_mix=False)
    key.data.foreach_set('co',q.ravel())
    key.value=1.
    assert np.max(np.abs((q[:,0]-p[:,0]).mean(axis=1)))<1e-6
    return dict(count=n,raised=int((amount>.2).sum()),max_lift_local=float(max(lift)),seed=seed)
