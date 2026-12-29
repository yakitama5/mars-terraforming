"""離床時の実面検査。NumPyのみ。引き込みを止めた対照と撮影用の動きを同じ面で比較する。"""
import json
from pathlib import Path
import sys

import numpy as np


ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene05'
LIMIT=.030   # 30mm以遠は下限値。これより近い三角形対は実距離を求める。
SEATED_MM=.0001  # 支持時の接触許容差0.1µm。解放後はこれより離す。
EPS=1.e-9    # 判定単位はm。厳密な貫通に加えて接触も検出する。


def dot(a,b):
    return np.einsum('...i,...i->...',a,b)


def divide(x,y):
    return np.divide(x,y,out=np.zeros_like(x),where=y!=0)


def inside(p,t,e,n):
    # 各辺に対し対頂点と同じ側。pは平面へ正射影しても結果が変わらない。
    sides=np.cross(n[:,None,:],e)
    return (dot(p[:,:,None,:]-t[:,None,:,:],sides[:,None,:,:])>=0).all(axis=2)


def face(a,ea,b,eb):
    """aの頂点からbの内部への垂線、aの辺がbを貫く交点を検査。"""
    n=np.cross(eb[:,0],eb[:,1])
    size=dot(n,n)[:,None]
    z=dot(a-b[:,:1],n[:,None,:])
    d2=np.where((size>0)&inside(a,b,eb,n),divide(z*z,size),np.inf).min(axis=1)
    den=dot(ea,n[:,None,:])
    s=divide(-z,den)
    hit=(den!=0)&(s>=0)&(s<=1)&inside(a+s[:,:,None]*ea,b,eb,n)
    return np.where(hit.any(axis=1),0.,d2)


def edges(a,ea,b,eb):
    """頂点と有限辺、および2辺の内部に両足のある共通垂線。"""
    w=a[:,:,None,:]-b[:,None,:,:]
    u,v=ea[:,:,None,:],eb[:,None,:,:]
    p=w-np.clip(divide(dot(w,v),dot(v,v)),0.,1.)[...,None]*v
    q=w+np.clip(divide(-dot(w,u),dot(u,u)),0.,1.)[...,None]*u
    d2=np.minimum(dot(p,p),dot(q,q))
    n=np.cross(u,v)
    size=dot(n,n)
    x=-dot(np.cross(w,v),n)
    y=-dot(np.cross(w,u),n)
    valid=(size>0)&(x>=0)&(x<=size)&(y>=0)&(y<=size)
    perp=np.where(valid,divide(dot(w,n)**2,size),np.inf)
    return np.minimum(d2,perp).min(axis=(1,2))


def distances(a,b):
    """対応する三角形対の距離。接触・交差は0。点や線への縮退も辺側で扱う。"""
    ea=np.roll(a,-1,axis=1)-a
    eb=np.roll(b,-1,axis=1)-b
    d2=np.minimum(face(a,ea,b,eb),face(b,eb,a,ea))
    return np.sqrt(np.minimum(d2,edges(a,ea,b,eb)))


def nearby(points,faces,vehicle):
    """部品全体、個々の三角形の順に座標軸方向の分離が30mm以上の組を除く。"""
    lo=vehicle.min(axis=1)-LIMIT
    hi=vehicle.max(axis=1)+LIMIT
    for k,cloud in enumerate(points):
        near=np.flatnonzero(((cloud.max(0)>=lo)&(cloud.min(0)<=hi)).all(axis=1))
        if not len(near):continue
        tri=cloud[faces]
        low,high=tri.min(axis=1),tri.max(axis=1)
        mask=(high[:,None,2]>=lo[near,2])&(low[:,None,2]<=hi[near,2])
        for j in (0,1):
            mask&=(high[:,None,j]>=lo[near,j])&(low[:,None,j]<=hi[near,j])
        a,b=np.nonzero(mask)
        if len(a):yield np.full(len(a),k),a,near[b]


def scan(points,faces,vehicle,frames):
    # 元の配列の面番号を維持。最小値の時点と該当する面、全交差時刻を残す。
    pairs=list(nearby(points,faces,vehicle))
    gap=np.full(len(frames),LIMIT)
    count=np.zeros(len(frames),int)
    witness=None
    if pairs:
        t,l,r=(np.concatenate(v) for v in zip(*pairs))
        dist=np.empty(len(t))
        for i in range(0,len(t),4096):
            s=slice(i,i+4096)
            dist[s]=distances(points[t[s,None],faces[l[s]]],vehicle[r[s]])
        assert np.isfinite(dist).all()
        np.minimum.at(gap,t,dist)
        np.add.at(count,t[dist<=EPS],1)
        j=dist.argmin()
        if dist[j]<LIMIT:
            witness=dict(frame=float(frames[t[j]]),jaw_face=int(l[j]),vehicle_face=int(r[j]))
    return dict(min_mm=float(gap.min()*1000),after_F347_mm=float(gap[frames>=347].min()*1000),
                closest=witness,hits=[[float(frames[k]),int(count[k])]for k in np.flatnonzero(count)],
                gap_mm=(gap*1000).tolist())


def place(data,prefix,cloud,piston):
    a=data[prefix+'rotation']
    m=data[prefix+'bind']
    direction=data[prefix+'direction']
    z=data[prefix+'stroke'] if piston else np.zeros_like(a)
    q=cloud[None,:,:]+z[:,None,None]*direction
    x,y=q[:,:,0].copy(),q[:,:,1].copy()
    u,v=np.cos(a[:,None]),np.sin(a[:,None])
    q[:,:,0],q[:,:,1]=u*x-v*y,v*x+u*y
    out=q@m[:3,:3].T+m[:3,3]
    out[:,:,2]-=data['heights'][:,None]
    return out


def support(cap,shield):
    """上面の各頂点から直上の遮熱板まで。直下に潜り込んだ場合は負値にする。"""
    plane=shield[:,:,2].min()
    bottom=shield[shield[:,:,2].max(axis=1)<plane+1.e-5]
    e=np.roll(bottom,-1,axis=1)-bottom
    n=np.cross(e[:,0],e[:,1])
    # 各頂点を通る鉛直線と実面の交点を求める。
    good=np.abs(n[:,2])>1.e-12
    n,e,bottom=n[good],e[good],bottom[good]
    dz=dot(bottom[:,:1,:]-cap[None,:,:],n[:,None,:])/n[:,None,2]
    hit=inside(cap[None,:,:]+dz[:,:,None]*[0.,0.,1.],bottom,e,n)
    return np.where(hit,dz,np.inf).min(axis=0)*1000


def rendered(folder,frames,data):
    """原画の記録があれば、露光中心の評価位置を補間と照合する。"""
    samples={}
    for f in frames[(frames%1)==0]:
        path=folder/'frames'/f'{int(f):04}.json'
        if not path.exists():continue
        pose=json.loads(path.read_text())['vfx']['passage']['piston_local_z']
        error=[]
        for i in range(4):
            prefix=f'jaw{i}_'
            name=data[prefix+'names'][1]
            expected=data[prefix+'stroke'][frames==f][0]
            error.append(float(abs(pose[name]-expected)))
        samples[str(int(f))]=max(error)
    return samples


def check(folder):
    with np.load(folder/'passage.npz') as geo:
        skin=geo['fairing'][geo['fins']].astype(float)
    with np.load(folder/'release.npz') as geo:
        data=dict(geo)
    shield=data['shield'][data['shield_faces']].astype(float)
    frames=data['frames']
    assert np.array_equal(frames,np.arange(344.75,358.01,1/32))
    result=dict(frames=frames.tolist(),skin_faces=len(skin),shield_faces=len(shield),
                saturation_mm=LIMIT*1000,contact_tolerance_m=EPS,support_tolerance_mm=SEATED_MM,jaws=[])
    failures=[]
    result['rendered_local_error']=rendered(folder,frames,data)
    if max(result['rendered_local_error'].values(),default=0.)>1.e-6:failures.append('pose')
    for jaw in range(4):
        prefix=f'jaw{jaw}_'
        names=data[prefix+'names'].tolist()
        assert names[1].startswith('Manifold feeds') and any(n.startswith('Return') for n in names)
        parts={}
        # 固定側と共通のヒンジ座標で検査。bindの倍率で機体の実寸へ戻す。
        basis=data[prefix+'bind'][:3,:3].astype(float)
        piston=data[prefix+'1']+data[prefix+'stroke'][:,None,None]*data[prefix+'direction']
        piston=piston@basis.T
        guide=[i for i,n in enumerate(names) if n.startswith('Blind socket')]
        if len(guide)!=1:failures.append((jaw,'socket'))
        result['jaws'].append(parts)
        for j,name in enumerate(names):
            key=prefix+str(j)
            cloud,faces=data[key].astype(float),data[key+'_faces']
            assert len(faces) and np.isfinite(cloud).all()
            points=place(data,prefix,cloud,j==1)
            rec=parts[name]=dict(vertices=len(cloud),faces=len(faces))
            for target,vehicle in [('skin',skin),('shield',shield)]:
                rec[target]=scan(points,faces,vehicle,frames)
                if rec[target]['hits']:failures.append((name,target))
            if j!=1:
                fixed=(cloud@basis.T)[faces]
                rec['piston']=scan(piston,data[prefix+'1_faces'],fixed,frames)
                if rec['piston']['hits']:failures.append((name,'piston'))
                if j in guide:
                    # 底と外周を含めた水密性。辺が両向きに1回ずつ存在すること。
                    edges=np.column_stack([faces.ravel(),np.roll(faces,-1,axis=1).ravel()])
                    directed=set(map(tuple,edges))
                    if len(directed)!=len(edges) or any((v,u) not in directed for u,v in directed):
                        failures.append((name,'open'))
                    print(name,'piston min mm',rec['piston']['min_mm'],flush=True)
            if j==1:
                # 対照は撮影時の支持面を剛体のまま回し、ピストンの変位だけを0に戻す。
                before=place(data,prefix,cloud,False)
                rec['locked_skin']=scan(before,faces,skin,frames)
                hits=rec['locked_skin']['hits']
                drop=(before[:,0,2]-points[:,0,2])*1000
                cap=points[8][points[8,:,2]>points[8,:,2].max()-1.e-5]
                dz=support(cap,shield)
                gap=np.array(rec['shield']['gap_mm'])
                seated=(dz>=0)&(dz<=SEATED_MM)
                if not (seated.all() and np.all(gap[frames<=345]<=SEATED_MM)
                        and np.all(gap[frames>345]>SEATED_MM)):failures.append((name,'seat'))
                rec.update(cap_m=cap.tolist(),cap_to_shield_mm=[float(d) if np.isfinite(d) else None for d in dz],
                           drop_mm=drop.tolist())
                if not (hits and any(348<=f<349 for f,n in hits)):failures.append((name,'control'))
                if not (np.max(abs(drop[frames<=345]))<.001
                        and np.max(abs(drop[frames>=347]-45.144885))<.01
                        and np.min(np.diff(drop))>=-1.e-5):failures.append((name,'support'))
                print(name,'control',hits[:1],hits[-1:],'support mm',rec['shield']['gap_mm'][8],
                      'skin mm',rec['skin']['min_mm'],flush=True)
    result['jaw_faces']=sum(r['faces'] for parts in result['jaws'] for r in parts.values())
    result['failures']=failures
    (folder/'release_contact.json').write_text(json.dumps(result,ensure_ascii=False,allow_nan=False)+'\n')
    if failures:raise ValueError(failures)
    print('VERIFIED',len(frames),'frames, 4 jaws, no intersections',flush=True)


if __name__=='__main__':
    check(ROOT/sys.argv[1])
