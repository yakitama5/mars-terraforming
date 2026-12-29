"""衣装の狭い範囲で量子化によるウェイトの傾きと段差を整える。"""
import numpy as np

def fade(t):
    x=np.clip(t,0.,1.)
    return x*x*(3-2*x)

# 背中側の外縁、背中の下縁、背面中央、脇の縁、前の肩当て
areas={
    'top':[[-66,-148,710],[-75,-139,710],[-84,-139,689],[-67,-137,723],[-96,-120,703],[-66,-156,696]],
    'edge':[[-102,-108,696],[-106,-122,687],[-106,-133,674]],
    'hem':[[-84,-151,644],[-84,-158,654],[-78,-159,653],[-82,-163,657]],
    'back':[[-66,-144,662],[-70,-143,654],[-66,-148,649]],
    'axilla':[[-60,-184,670]],
    'front':[[74,-119,731],[66,-118,721],[61,-129,740],[49,-150,719],[72,-115,738],[61,-116,758]],
}
def distance(p,tag):
    return np.linalg.norm(p[:,None]-areas[tag],axis=2).min(1)

def relax(p,w,tag,rad,sigma,amount=1.,linear=0.):
    d=distance(p,tag)
    idx=np.flatnonzero(d<rad)
    src=np.flatnonzero(d<rad+3.5*sigma)
    q=p[src][None]-p[idx][:,None]
    basis=np.exp(-.5*(q*q).sum(2)/sigma**2)
    basis/=basis.sum(1,keepdims=True)
    target=basis@w[src]
    if linear:
        moment=np.einsum('ij,ijk->ik',basis,q)
        cov=np.einsum('ijk,ijl->ikl',q,basis[:,:,None]*q)
        slope=np.linalg.solve(cov+np.eye(3)*.05,moment[:,:,None])[:,:,0]
        scaled=np.einsum('ijk,ik->ij',q,slope)
        tangent=(basis*(1-scaled))
        tangent/=np.maximum(1.e-6,tangent.sum(1,keepdims=True))
        target+=linear*(tangent@w[src]-target)
    diff=(target-w[idx])*fade((rad-d[idx])/(rad*.54))[:,None]*amount
    return idx,diff

def settle(body):
    from footing import get_xyz
    p=get_xyz(body.data.vertices)*1000.
    x,y,z=p.T
    ids=np.flatnonzero((z>570)&(y< -71)&(y> -270)&(abs(x)<140))
    q=p[ids].astype(float)
    w=np.zeros((len(ids),len(body.vertex_groups)))
    for j,i in enumerate(ids):
        for g in body.data.vertices[int(i)].groups:w[j,g.group]=g.weight
    active=(w>0).any(0)
    groups=np.flatnonzero(active)
    old=w[:,active]
    update=np.zeros_like(old)
    params={'top':(11,1.7,.74,.005),'edge':(12,4.5,0.,.009),'hem':(14,3.5,.9,.033),'back':(14,8,0.,.032),'axilla':(10,3.,.85,.007),'front':(20,9.,.5,.015)}
    for tag,(radius,sigma,linear,limit) in params.items():
        use,delta=relax(q,old,tag,radius,sigma,linear=linear)
        delta*=np.minimum(1.,limit/np.maximum(.000001,abs(delta).max(1)))[:,None]
        # 領域の重なる箇所は手前にある折り目へ滑らかにつなぐ。
        if tag in ('hem','back'):
            x=q[use,0]
            delta*=((fade((-x-69)/8) if tag=='hem' else fade((x+77)/8)))[:,None]
        # 下縁は投げる前の輪郭を残し、毛皮の内側は稜線に触れる部分を中心に扱う。
        if tag=='hem':
            edge=np.linalg.norm(q[use]-[-84,-150.5,644],axis=1)
            delta*=(.80+.20*fade((10.-edge)/6.))[:,None]
        if tag=='front':delta*=fade((q[use,0]-50)/12)[:,None]
        update[use]+=delta
    result=np.maximum(0.,old+update)
    result/=np.maximum(result.sum(1,keepdims=True),1.e-8)
    edit=abs(result-old)>1.e-6
    for j,k in zip(*np.where(edit)):
        body.vertex_groups[int(groups[k])].add([int(ids[j])],float(result[j,k]),'REPLACE')
    body.data.update()
    return dict(points=int(edit.any(1).sum()),max=float(abs(result-old).max()))
