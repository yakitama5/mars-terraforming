"""砂は煙にせず各粒を真空中で飛ばす。着地と再衝突は変形中の実地形で解く。"""
import numpy as np
from mare import flight,smooth,G

COUNT=132873


def deformation(n):
    def step(x):
        u=np.clip(x,0.,1.)
        return u**3*(10.+u*(-15.+6.*u))
    return 1.14*step((n-105.)/6.5)-.14*step((n-111.5)/8.)


def surface(field,x,y,n):
    s=field.sample(x,y)
    return s+(field.sample(x,y,True)-s)*deformation(n)


def clearance(field,p,v,begin,t,edge):
    q,_=flight(p,v,t)
    return q[:,2]-edge-surface(field,q[:,0],q[:,1],begin+30.*t)


def intercept(field,p,v,begin,edge):
    hit=np.full(len(p),np.inf)
    # 帰路だけを放物線の閉形式で求めると、斜面や土手を通過してしまう。
    for i in range(1,139):
        idx=np.flatnonzero(~np.isfinite(hit))
        if not len(idx):
            break
        t=np.full(len(idx),i/78.)
        d=clearance(field,p[idx],v[idx],begin[idx],t,edge[idx])
        hit[idx[d<=0.]]=i/78.
    if not np.isfinite(hit).all():
        raise ValueError('落下時刻のない粒')
    start=hit-1./78.
    for _ in range(19):
        m=.5*(start+hit)
        floating=clearance(field,p,v,begin,m,edge)>0.
        start=np.where(floating,m,start)
        hit=np.where(floating,hit,m)
    return hit


class Cloud:
    def __init__(self,field,total=COUNT):
        rng=np.random.default_rng(19690720)
        self.field=field
        # 先端の貫入と太い肩部の通過で砂の出る時刻と向きを分ける。
        late=rng.random(total)<.349
        born=self.born=105.013+np.where(late,3.48+4.63*rng.beta(1.6,3.27,total),
                                       3.91*rng.beta(1.17,3.1,total))
        stream=rng.integers(0,11,total)
        jets=np.array([.16,.43,.49,1.37,2.06,2.84,3.26,4.06,4.77,5.77,6.04])
        theta=jets[stream]+rng.normal(0.,.173,total)
        theta[::4]=rng.uniform(0.,np.pi*2.,len(theta[::4]))
        coarse=rng.random(total)<.052
        size=self.size=np.where(coarse,.000573+.00283*rng.random(total)**2.64,
                               rng.lognormal(-7.97,.451,total).clip(.000096,.000694))
        size[::2371]=rng.uniform(.00283,.00462,len(size[::2371]))
        edge=self.edge=size*rng.uniform(.21,.38,total)
        r=.012+.0225*smooth((born-105.)/5.1)+.004*rng.random(total)
        x=r*np.cos(theta)
        y=r*np.sin(theta)
        z=surface(field,x,y,born)+edge
        self.p=p=np.column_stack((x,y,z))
        slope=np.array([.83,.56,.76,.64,1.13,.924,.52,.33,.53,.71,1.21])[stream]
        energy=(rng.beta(1.86,3.19,total)*.821+.167)*np.where(coarse,.732,1.0)
        energy*=1.-.248*late
        pitch=np.clip(slope+rng.normal(0.,.174,total),.295,1.345)
        phi=theta+rng.normal(0.,.194,total)
        self.v=v=np.column_stack((np.cos(phi)*np.cos(pitch)*energy,
                                   np.sin(phi)*np.cos(pitch)*energy,
                                   np.sin(pitch)*energy+.091))
        # 斜面そのものが上昇している間は法線方向に十分な押し出しが必要。
        # 土手の勾配と上昇速度の両方を含む、最初の接線に沿って計算する。
        for dt in (.0001,.0008,.002,.0045,.008,.0129,.023):
            extra=clearance(field,p,v,born,np.full(total,dt),edge)
            v[:,2]+=np.maximum(0.,.044-extra/dt)
        self.w=rng.uniform(-14.,14.,total)
        self.a=rng.uniform(0.,2.*np.pi,total)
        self.first=first=intercept(field,p,v,born,edge)
        self.q,vel=flight(p,v,first)
        rebound=np.clip(-vel[:,2],0.,1.24)*rng.uniform(.062,.348,total)
        skid=rng.uniform(.145,.614,total)
        self.rebound=vel*skid[:,None]
        self.rebound[:,2]=rebound
        self.second=intercept(field,self.q,self.rebound,born+30.*first,edge)
        # 小さい再跳躍が衝突面の接線より下にある場合はそのまま付着。
        immediate=clearance(field,self.q,self.rebound,born+30.*first,np.full(total,.001),edge)
        self.second[immediate<=0.]=0.
        self.rest,_=flight(self.q,self.rebound,self.second)
        self.stop=born+30.*(first+self.second)
        self.rest[:,2]=field.sample(*self.rest[:,:2].T,True)+edge

    def state(self,n):
        t=np.maximum(0.,(n-self.born)/30.)
        delay=np.clip(t-self.first,0.,self.second)
        loc,vel=flight(self.p,self.v,t)
        q,w=flight(self.q,self.rebound,delay)
        past=t>=self.first
        settled=n>=self.stop
        loc[past]=q[past]
        vel[past]=w[past]
        vel[settled]=0.
        if n<120.:
            idx=np.flatnonzero(settled)
            loc[idx,2]=surface(self.field,*loc[idx,:2].T,n)+self.edge[idx]
        else:
            loc[settled]=self.rest[settled]
        angle=self.a+self.w*(np.minimum(t,self.first)+.48*delay)
        return loc,vel,angle,n>=self.born

    def metrics(self):
        t=np.linspace(.27,.73,len(self.first))*self.first
        sample=min(.25/30,.185*self.first.min())
        before,mid,after=(flight(self.p,self.v,t+d)[0] for d in (-sample,0.,sample))
        g=((after-mid)-(mid-before))/sample**2
        error=np.max(np.abs(g+[0.,0.,G]))
        touch=clearance(self.field,self.p,self.v,self.born,self.first,self.edge)
        next_=clearance(self.field,self.q,self.rebound,self.born+30.*self.first,self.second,self.edge)
        z=self.field.sample(*self.rest[:,:2].T,True)+self.edge
        return dict(total=len(g),gravity_m_s2=G,step_s=sample,gravity_error=float(error),
                    birth=[self.born.min(),self.born.max()],last_impact=self.stop.max(),
                    max_speed=float(np.linalg.norm(self.v,axis=1).max()),
                    apex_m=float((self.v[:,2]**2/(2.*G)).max()),
                    first_mm=float(np.abs(touch).max()*1000.),second_mm=float(np.abs(next_).max()*1000.),
                    rest_mm=float(np.abs(self.rest[:,2]-z).max()*1000.))


class Throw:
    def __init__(self,sc,root,field,mat):
        from regolith import geometry,grains,attach
        import breccia
        self.cloud=c=Cloud(field)
        self.groups=[]
        rng=np.random.default_rng(368)
        faces=[]
        offset=0
        grade=(c.size>.000461).astype(int)+(c.size>.00128)
        for level in range(3):
            use=np.flatnonzero(grade==level)
            if level==0:
                pts,ids=grains(rng,c.size[use])
            else:
                pts,ids=breccia.split(rng,c.size[use],level-1)
            # 粒の最下点を着地検査に使う厚みに統一。厚みは全露光時刻で不変。
            pts[:,:,2]*=(c.edge[use]/np.maximum(1.e-8,-pts[:,:,2].min(axis=1)))[:,None]
            self.groups.append((use,pts))
            faces.append(ids+offset)
            offset+=pts.shape[0]*pts.shape[1]
        self.obj=o=attach(sc,root,geometry('Ejecta',self.coords(114),np.vstack(faces),mat),'Ballistic spray')
        o.shape_key_add(name='Shutter centre')
        self.keys=[o.shape_key_add(name=k) for k in ('Open','Close')]

    def coords(self,n):
        from regolith import rotate
        xyz,vel,a,born=self.cloud.state(n)
        geometry=[]
        for use,pts in self.groups:
            points=xyz[use,None,:]+rotate(pts,a[use])
            points[~born[use],:,:]=xyz[use[~born[use]],None,:]
            geometry.append(points.reshape(-1,3))
        return np.vstack(geometry).astype('f')

    def show(self,n,frame):
        from camera_path import linear
        c=self.cloud
        o=self.obj
        o.hide_render=o.hide_viewport=n<105
        if n<105:
            return dict(flying=0,landed=0)
        me=o.data
        # 三枚のシェイプキーでシャッター端の重力と着地後の停止も反映する。
        ks=me.shape_keys
        ks.animation_data_clear()
        frame0=min(181,n)
        positions=self.coords(frame0).ravel()
        me.vertices.foreach_set('co',positions)
        ks.key_blocks[0].data.foreach_set('co',positions)
        for key,delta in zip(self.keys,(-.25,.25)):
            key.data.foreach_set('co',self.coords(frame0+delta).ravel())
            for dt in (-.25,0.,.25):
                key.value=float(dt==delta)
                key.keyframe_insert('value',frame=frame+dt)
            key.value=0.
        linear(ks)
        me.update()
        airborne=(n>=c.born)&(n<c.stop)
        return dict(flying=int(airborne.sum()),landed=int((n>=c.stop).sum()))
