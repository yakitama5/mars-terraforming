"""CPU独立検査。露光中心・両端で粒を台から腕へ変換し、斜め射線と各三角形の実距離を数える。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import json
import numpy as np
import deluge_bake as source
import deluge


def dot(a,b):return np.einsum('...i,...i->...',a,b)


def distances(x,t):
    # 最近点が面内にあるときは平面距離。それ以外は各有限辺までの最短距離。
    edge=np.roll(t,-1,axis=1)-t
    normal=np.cross(edge[:,0],edge[:,1])
    dif=x[:,None,:]-t
    side=dot(np.cross(edge,dif),normal[:,None,:])
    h=dot(normal,normal)
    dist=dot(dif[:,0],normal)**2/np.maximum(h,1.e-30)
    proj=dot(dif,edge)/np.maximum(dot(edge,edge),1.e-30)
    residual=dif-np.clip(proj,0.,1.)[:,:,None]*edge
    nearest=dot(residual,residual).min(axis=1)
    return np.sqrt(np.where((h>0)&(side>=0).all(axis=1),dist,nearest))


class Surface:
    def __init__(self,t):
        self.t=t
        self.lo=t.min(axis=1)
        self.hi=t.max(axis=1)
        self.min=self.lo.min(axis=0)
        self.max=self.hi.max(axis=0)
        # 斜め方向への交差数を半直線で判定。配管の相互重複はサブメッシュごとに判定する。
        ray=np.array([.11317,-.036721,1.])
        e=t[:,1]-t[:,0]
        v=t[:,2]-t[:,0]
        det=dot(e,np.cross(v,-ray))
        valid=abs(det)>1.e-13
        self.inv=np.linalg.inv(np.stack((e,v,np.broadcast_to(-ray,e.shape)),axis=2)[valid])
        self.start=t[valid,0]

    def overlap(self,xyz,bound):
        ids=np.flatnonzero(((xyz+bound[:,None]>=self.min)&(xyz-bound[:,None]<=self.max)).all(1))
        if not len(ids):return ids,ids
        p=xyz[ids]
        w=bound[ids,None]
        u,v,t=np.einsum('ijk,nik->jni',self.inv,p[:,None,:]-self.start,optimize=False)
        count=((u>=0)&(v>=0)&(u+v<=1)&(t>=0)).sum(axis=1)
        near=np.ones((len(ids),len(self.t)),bool)
        for axis in range(3):
            near&=(p[:,axis,None]+w>=self.lo[:,axis])&(p[:,axis,None]-w<=self.hi[:,axis])
        a,b=np.nonzero(near)
        touching=distances(p[a],self.t[b])<=w[a,0]
        return ids[count%2==1],ids[np.unique(a[touching])]


class Verify:
    def __init__(self,geo):
        self.geo=geo
        self.parts={}
        for j in range(4):
            key=f'jaw{j}_'
            for i,name in enumerate(geo[key+'names']):
                v=geo[key+str(i)].astype(float)
                faces=geo[key+str(i)+'_faces']
                self.parts[j,i]=Surface(v[faces])

    def test(self,f,pos,speed,radius,keep,ids):
        raw_inside=set()
        fail=[]
        counts=[]
        for dt in (-.25,0.,.25):
            time=f+dt
            xyz=pos+speed*(dt/30.)
            contacts=set()
            for j in range(4):
                key=f'jaw{j}_'
                m=self.geo[key+'bind'].astype(float)
                row=np.argmin(abs(time-self.geo['frames']))
                a=self.geo[key+'rotation'][row]
                c,s=np.cos(a),np.sin(a)
                matrix=m[:3,:3]@np.array([[c,-s,0],[s,c,0],[0,0,1]])
                local=np.linalg.solve(matrix,(xyz-m[:3,3]).T).T
                widths=radius/np.linalg.svd(matrix,compute_uv=False).min()
                for i,name in enumerate(self.geo[key+'names']):
                    body=local
                    if i==1:
                        body=local-self.geo[key+'stroke'][row]*self.geo[key+'direction']
                    inside,touch=self.parts[j,i].overlap(body,widths)
                    if dt==0 and i==0:raw_inside.update(map(int,ids[inside]))
                    hits=np.union1d(inside,touch)
                    contacts.update(map(int,ids[hits]))
                    active=hits[keep[hits]]
                    if len(active):
                        fail.append([float(time),str(name),ids[active].tolist()])
            counts.append(len(contacts))
        return sorted(raw_inside),counts,fail


def witnesses(w,b,geo,events):
    # 焼付けは各コマの位置と速度から前進した。ここでは放出点から直接積分して記録面を照合。
    from wind_integral import _gauss
    from drizzle import pressure
    from scud import pulse
    import spray
    stats={}
    for kind in ('primary','incident'):
        table=events[kind]
        ids=table[:,0].astype(int)
        born,hit=table[:,1],table[:,2]
        age=(hit-born)/30.
        if kind=='primary':
            start=w.port[ids,:3]+w.noise[ids]*.072
            speed=w.port[ids,3:]*(1.+.134*np.sin(.45*(born+97)[:,None]))
            speed+=w.noise[ids]*(1.179+.486*pulse((born-144)/18.)[:,None])
            speed[:,2]*=.4+.6*pressure(born+97)
            xyz,_=spray.travel(start,speed,age)
            drift=np.array([_gauss(t/30.,u/30.,144./30.,18./30.)[0] for t,u in zip(born,hit)])
            xyz[:,:2]+=drift[:,None]*1.302*start[:,:2]
        else:
            xyz,_=spray.travel(b.source[ids],b.surge[ids],age+b.bounds[ids])
        error=np.full(len(ids),np.nan)
        for j in range(4):
            key=f'jaw{j}_'
            m=geo[key+'bind'].astype(float)
            for k in range(len(geo[key+'names'])):
                use=(table[:,3]==j)&(table[:,4]==k)
                angle=np.interp(hit[use],geo['frames'],geo[key+'rotation'])
                local=np.linalg.solve(m[:3,:3],(xyz[use]-m[:3,3]).T).T
                x,y,z=local.T
                c,s=np.cos(angle),np.sin(angle)
                if k==1:z=z-np.interp(hit[use],geo['frames'],geo[key+'stroke'])
                ids_face=geo[key+str(k)+'_faces'][table[use,5].astype(int)]
                tri=geo[key+str(k)][ids_face].astype(float)
                d=distances(np.column_stack([c*x+s*y,c*y-s*x,z]),tri)
                error[use]=d*np.linalg.svd(m[:3,:3],compute_uv=False).min()-table[use,6]
        stats[kind]=dict(count=len(error),min_mm=float(error.min()*1000),max_mm=float(error.max()*1000))
        print('CONTACT',kind,stats[kind],flush=True)
        assert np.max(abs(error))<.001
    return stats


def verify():
    with np.load(source.REF) as d:q=Verify(dict(d))
    w,b=source.rig()
    apply=deluge.absorb
    deluge.absorb=lambda kind,f,age,width:width
    old=np.load(deluge.ROOT.parent/'reviews/I08k/inside.npz')
    with np.load(deluge.TABLE) as tab:events=dict(tab)
    results=dict(witness=witnesses(w,b,q.geo,events))
    failures=[]
    for kind in source.NAMES[:3]:
        frames={}
        totals=np.zeros(6,int)
        peak=-np.inf
        born_max=-np.inf
        for f in (range(254,479) if kind=='rebound' else range(65,528)):
            pos,v,r,age,born,left,_,_=source.raw(w,b,kind,f)
            exposed=apply(kind,f,age,r)
            # 不連続な順序で引いても放出時刻が一致した粒だけを全ての接触後コマで消す。
            table=events[kind]
            particle=table[:,0].astype(int)
            dead=(abs(born[particle]-table[:,1])<1.e-6)&(f+.25>=table[:,2])
            expected=r.copy()
            expected[particle[dead]]=0.
            assert np.array_equal(exposed,expected),(f,kind)
            if kind=='primary':stretch=1.7+5*np.exp(-3.2*age)
            elif kind=='secondary':stretch=1.81
            else:stretch=1.36+2.74*np.exp(-7.8*age)
            bound=r*stretch
            top=pos[:,2]+abs(v[:,2])/120.+bound
            peak=max(peak,top[r>0].max(initial=-1.))
            born_max=max(born_max,top[(r>0)&(age<1/30.)].max(initial=-1.))
            ids=np.flatnonzero((r>0)&(top>=3.53)&(pos[:,2]-abs(v[:,2])/120.-bound<=4.23))
            live=int(np.count_nonzero(r))
            left=int(np.count_nonzero(exposed))
            inside,counts,fail=([],[0,0,0],[])
            if len(ids):
                inside,counts,fail=q.test(f,pos[ids],v[ids],bound[ids],exposed[ids]>0,ids)
            if kind=='primary' and f'f{f}' in old:
                expected=sorted(old[f'f{f}'][:,0].astype(int).tolist())
                assert inside==expected,(f,len(inside),len(expected))
            if fail:failures.append((kind,fail))
            row=[live,left,len(inside),*counts]
            totals+=row
            frames[f]=row
            # 旧版で指摘された3粒は前後の放出周期を含めて記録。
            for id in (12247,5892,12024) if kind=='primary' else ():
                if 345<=f<=415:
                    results.setdefault(str(id),[]).append([f,float(born[id]),float(r[id]),float(exposed[id])])
        results[kind]=dict(frames=frames,totals=totals.tolist(),top_m=float(peak),first_frame_m=float(born_max))
        print('CHECK',kind,totals,peak,born_max,len(failures),flush=True)
    results.update(columns=['old','new','old_arm_inside','old_before','old_center','old_after'],failures=failures,
                   table=source.sha(deluge.TABLE),geometry=source.sha(source.REF))
    (deluge.TABLE.parent/'checks.json').write_text(json.dumps(results))
    assert not failures,failures[:3]


if __name__=='__main__':
    deluge.TABLE=deluge.ARMS
    verify()
