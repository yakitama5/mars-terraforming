"""機体に固定した白灯の面の割れと、窓の鋲の真下の濃さを追跡する。"""
from glass import view,signed
from timeline import *
import numpy as np


DOOR={179:(816,480),181:(822,471),184:(835,459),190:(872,429),197:(914,396)}
FACES=(190,197,204,205,206,207,208,209,210,211,212,219)


def test(name,proof='beacon'):
    assert proof in ('beacon','pulse')
    root=OUT/'scene07'/name
    local=read(OUT/'scene07/dome04/seat.json')['local']
    result={}
    for file in sorted((root/'frames').glob('*.png')):
        frame=signed(file)
        f=int(file.stem)
        row=frame['state']
        assert f==frame['frame']
        lights=row.get('navigation')
        if not lights:continue
        q=min(1.,abs((f+40)%45-23.)*.25)
        power=22.*(1.-q**3*(10.+q*(-15.+6.*q)))
        assert len(lights)==6
        assert all(abs(v-(power if k.startswith('strobe')else 2.47))<.00001 for k,v in lights.items())
        data=dict(file=frame['sha256'],power=power)
        result[f]=data
        extra=proof=='pulse'and (249<=f<=257 or 294<=f<=302)
        if not extra and f not in [*DOOR,*FACES]:continue
        im=get(file)
        scale=im.shape[1]/1280.
        y=im@np.array([.0722,.7152,.2126])
        if f in DOOR and scale==1.:
            a,b=DOOR[f]
            u=y[b,[a-4,a,a+4]]
            data['pillar']=dict(luma=u.tolist(),dip=float((u[0]+u[2])*.5-u[1]))
            print(f,'pillar',u.round().astype(int).tolist(),round(data['pillar']['dip'],1))
        if not extra and f not in FACES:continue
        c,h,t=view(row['view'])(dict(local=local,points=[[0,0,0],[0,0,.12],[0,0,-.078]]))*scale
        r=np.linalg.norm(c-h)
        y0,x0=np.mgrid[:im.shape[0],:im.shape[1]]
        vec=np.stack([x0+.5-c[0],y0+.5-c[1]],-1)
        arc=np.linalg.norm(vec,axis=2)/r
        d=vec@(h-c)/(r*r)
        inner=(arc<.8)&(d>.04)
        if extra and int(inner.sum())<4:continue
        mask=arc<1.2
        hot=(np.max(im,axis=2)==255)
        grad=cv2.Sobel(y,cv2.CV_64F,0,1,ksize=3)/8.
        data['lens']=dict(center=c.tolist(),r=float(r),base=t.tolist(),
            values=np.percentile(y[inner],[5,50,95,100]).tolist(),max_gradient=np.percentile(abs(grad[inner]),99),
            clip=int((hot&mask).sum()),area=int(mask.sum()))
        if proof=='pulse':
            # I11iと同じ範囲。中心から縁へ向かう明暗と色の飽和を別に数える。
            lens=(arc<.8)&(vec@np.array([0.,-1.])>.12*r)
            if not lens.any():continue
            bins=[]
            for a,b in [(.0,.38),(.38,.59),(.59,.80)]:
                sample=y[lens&(arc>=a)&(arc<b)]
                bins.append(round(float(np.mean(sample)),3)if sample.size else None)
            data['core']=dict(area=int(lens.sum()),white=int((np.min(im[lens],1)==255).sum()),
                 levels=np.percentile(y[lens],[2,10,50,90,98]).tolist(),radial=bins)
        print(f,'light',power,round(data['lens']['max_gradient'],1),int(data['lens']['values'][2]),data['lens']['clip'])
    assert result
    for f in range(205,212):
        if f in result:assert result[f]['power']>0
    (root/'qa').mkdir(exist_ok=True)
    dump(root/f'qa/{proof}.json',result)


if __name__=='__main__':test(*sys.argv[1:])
