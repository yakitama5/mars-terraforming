"""散水、二次飛沫、剥離した氷。各粒の出発時刻と速度から露光中の軌跡を求める。"""
import bpy
import numpy as np
from materials import material
from flight import curve


def drops():
    m,s,out=material('Pressure-fed spindrift')
    node=s.node('BsdfPrincipled')
    s.set(node,Base_Color=(.658,.823,.987),Metallic=.12,Roughness=.117,IOR=1.333,
          Coat_Weight=.64,Coat_Roughness=.067,Transmission_Weight=.17)
    s.out(out,'Surface',node.outputs[0])
    return m


def flakes():
    m,s,out=material('Fractured insulation')
    node=s.node('BsdfPrincipled')
    s.set(node,Base_Color=(.936,.976,1.),Roughness=.395,IOR=1.31,Coat_Weight=.26)
    s.out(out,'Surface',node.outputs[0])
    return m


def value_noise(v):
    t=np.clip(v,0.,1.)
    return t*t*(3.-2.*t)


def stream(o,p,v):
    # 相対シェイプキー2枚で全粒子に固有の露光時速度を与える。
    k=o.key_blocks
    k[0].data.foreach_set('co',p.astype('f').ravel())
    k[1].data.foreach_set('co',(p+v/30.).astype('f').ravel())


def build(sc,parent,title,mesh,mat):
    obj=bpy.data.objects.new(title,mesh)
    sc.collection.objects.link(obj)
    obj.parent=parent
    mesh.materials.append(mat)
    obj.shape_key_add(name='Position')
    slope=obj.shape_key_add(name='Metres per frame')
    slope.slider_min=-2.
    slope.slider_max=2.
    obj.visible_shadow=False
    return obj


def animate(o,n,p,v):
    n=bpy.context.scene.frame_current
    coords=o.data.shape_keys
    stream(coords,p,v)
    o.data.vertices.foreach_set('co',p.astype('f').ravel())
    o.data.update()
    slope=coords.key_blocks[1]
    # 連続レンダーでも再開後の単発撮影でも、キーの前後に同じ勾配。
    coords.animation_data_clear()
    for dt in (-1.,0.,1.):
        slope.value=dt
        slope.keyframe_insert('value',frame=n+dt)
    from camera_path import linear
    linear(coords)
    slope.value=0.


class Flecks:
    def __init__(self,sc,parent,name,count,mat):
        self.name=name
        self.count=count
        faces=np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)])
        me=bpy.data.meshes.new(name)
        ids=(faces[None,:,:]+np.arange(count)[:,None,None]*6).reshape(-1,3)
        me.from_pydata([(0.,0.,0.)]*(count*6),[],ids.tolist())
        me.update()
        self.object=build(sc,parent,name,me,mat)

    def show(self,n,p=None,v=None,width=None,ratio=1.):
        o=self.object
        if p is None:
            o.hide_render=o.hide_viewport=True
            return 0
        o.hide_render=o.hide_viewport=False
        def norm(x):
            return x/np.maximum(.000001,np.linalg.norm(x,axis=1))[:,None]
        u=norm(v)
        s=norm(np.cross(u,np.array([0.,.65,.71])))
        t=np.cross(u,s)
        w=u*np.broadcast_to(ratio,(len(v),))[:,None]
        rays=np.stack([s,-s,t,-t,w,-w],axis=1)
        xyz=p[:,None,:]+rays*width[:,None,None]
        vel=np.broadcast_to(v[:,None,:],xyz.shape)
        animate(o,n,xyz,vel)
        return int((width>0.).sum())


# 発射台の配管から内向き・接線方向に打つ。正面のベルを覆い尽くさないよう左右に開く。
OUTLETS=np.array([[-11.4,-4.5,2.68,5.21,5.58,5.45],
                  [11.4,-4.5,2.68,-5.1,5.7,5.35],
                  [-9.18,-4.5,1.93,4.7,-5.8,7.1],
                  [9.18,-4.5,1.93,-4.2,-5.5,6.65],
                  [-8.76,1.73,.944,-1.41,5.41,9.36],
                  [8.76,1.73,.944,1.13,5.73,9.09],
                  [-5.1,7.45,.93,4.74,2.88,4.89],
                  [5.1,7.45,1.11,5.52,1.75,6.21],
                  [-4.9,-7.41,.91,-5.1,-3.2,8.55],
                  [4.9,-7.41,.91,4.9,-3.4,8.34]],float)


def wet(n):
    return curve(n,163,28)*(1.-curve(n,261,57))


def travel(p0,v0,t,k=.62,g=9.81):
    arc=(1.-np.exp(-k*t))/k
    p=p0+v0*arc[:,None]
    v=v0*np.exp(-k*t)[:,None]
    p[:,2]-=g*(t-arc)/k
    v[:,2]-=g*arc
    return p,v


class Firemain:
    def __init__(self,sc,pad):
        self.water=drops()
        self.sheet=Torrent(sc,pad,self.water)
        self.fan=Flood(sc,pad)
        self.rng=rng=np.random.default_rng(583)
        total=28952
        self.cloud=Flecks(sc,pad,'Deluge',total,self.water)
        ids=rng.integers(0,len(OUTLETS),total)
        self.port=OUTLETS[ids]
        self.noise=rng.normal(size=(total,3))
        self.epoch=rng.uniform(0.,1.,total)
        self.period=rng.uniform(1.55,2.19,total)
        self.size=rng.uniform(.004,.034,total)
        self.frag=Flecks(sc,pad,'Falling ice',1658,flakes())
        self.chips=self.generate_ice()
        self.splash=Flecks(sc,pad,'Splash crowns',12860,self.water)
        self.scatter=self.generate_splash()

    def generate_ice(self):
        rng=self.rng
        n=self.frag.count
        a=rng.uniform(0.,np.pi*2.,n)
        r=rng.uniform(6.77,7.19,n)
        z=rng.uniform(17.,33.,n)
        pos=np.c_[r*np.cos(a),r*np.sin(a),z]
        v=rng.normal(size=(n,3))*[.51,.51,1.91]+np.c_[2.3*np.cos(a),2.3*np.sin(a),0.*a]
        return pos,v,rng.normal(226.,32.,n),rng.uniform(.008,.093,n)**1.085

    def generate_splash(self):
        rng=self.rng
        n=self.splash.count
        a=rng.uniform(0.,np.pi*2,n)
        r=rng.uniform(8.2,10.13,n)
        z=rng.uniform(.01,.35,n)
        pos=np.c_[r*np.cos(a),r*np.sin(a),z]
        speed=rng.uniform(3.,10.,n)
        v=rng.normal(size=(n,3))*[1.5,1.5,.4]+np.c_[speed*np.cos(a),speed*np.sin(a),rng.uniform(1.,6.8,n)]
        return pos,v,rng.uniform(0.,1.,n),rng.uniform(.003,.028,n)

    def update(self,n):
        self.sheet.update(n)
        self.fan.update(n)
        if n<=161 or n>316:
            return [o.show(n) for o in (self.cloud,self.frag,self.splash)]
        t=np.mod(n/30.+self.epoch*self.period,self.period)
        intensity=wet(n)
        wind=curve(n,241,18)
        p0=self.port[:,:3]+self.noise*.072
        v0=self.port[:,3:]*(1.+.134*np.sin(n*.45-t[:,None]*13.5))+self.noise*(1.179+.486*wind)
        v0[:,2]*=.4+.6*intensity
        p,v=travel(p0,v0,t)
        p[:,:2]+=wind*t[:,None]**2*.651*p0[:,:2]
        v[:,:2]+=1.302*wind*t[:,None]*p0[:,:2]
        sizes=self.size*intensity*value_noise((n-163.-30*t)/11.)
        sizes*=value_noise((self.period-t)*14.)*value_noise((p[:,2]-.014)*12.)
        sizes*=value_noise((np.linalg.norm(p[:,:2],axis=1)-6.96)*1.21)
        jets=self.cloud.show(n,p,v,sizes,1.7+5.*np.exp(-3.2*t))
        pos,v0,birth,r=self.chips
        dt=(n-birth)/30.
        pos,v=travel(pos,v0,np.maximum(0.,dt),.347)
        size=r*value_noise(dt*8.)*value_noise(pos[:,2]-.11)*value_noise((316.-n)/21.)
        size*=value_noise((np.linalg.norm(pos[:,:2],axis=1)-7.1)*2.)
        ice=self.frag.show(n,pos,v,size,1.53)
        pos,v0,phase,r=self.scatter
        t=np.mod(n/30.+phase,1.)
        pos,v=travel(pos,v0*(.84+.36*wind),t,1.61)
        size=r*wet(n-7)*value_noise(pos[:,2]*13.)*value_noise((1.-t)*9.)
        spray=self.splash.show(n,pos,v,size,1.81)
        return [jets,ice,spray]


class Torrent:
    """加圧配管から出る連続した水と微細なリボン。管径は崩壊・着水で細くなる。"""
    def __init__(self,sc,pad,m):
        rng=np.random.default_rng(329)
        segments=53
        cross=7
        strands=32
        count=len(OUTLETS)*strands
        self.phase=rng.uniform(0.,6.28,(count,1))
        self.scale=rng.uniform(.029,.087,(count,1))
        self.scale[::strands]=.144
        self.ports=np.repeat(OUTLETS,strands,axis=0)
        self.arc=np.broadcast_to(np.linspace(0.,1.89,segments),(count,segments))
        self.wander=rng.normal(0.,1.,(count,1,3))
        self.wander[::strands]=0.
        self.cross=np.arange(cross)*np.pi*(2./cross)
        self.life=rng.uniform(.284,.724,(count,1))
        self.delay=rng.uniform(0.,4.,(count,1))
        self.hoses=np.arange(count*segments*cross).reshape((count,segments,cross))
        a=self.hoses[:,:-1]
        b=np.roll(a,-1,axis=-1)
        faces=np.stack([a,b,b+cross,a+cross],axis=-1).reshape((-1,4))
        me=bpy.data.meshes.new('Water sheets')
        me.from_pydata([(0.,0.,0.)]*(count*segments*cross),[],faces.tolist())
        me.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
        me.update()
        self.obj=build(sc,pad,'Deluge sheets',me,m)

    def mesh(self,n):
        t=self.arc
        clock=n/30.-t
        wetness=wet(n)
        kick=curve(n,241.,18.)
        source=self.ports[:,None,:3]
        initial=self.ports[:,None,3:]*(.18+.82*wetness)
        wiggle=np.sin(clock*12.37+self.phase)+.348*np.sin(clock*46.3+self.phase)
        wind=initial*(1.+.132*wiggle[:,:,None])
        wind+=self.wander*(.81+.44*np.sin(.62*wiggle+self.phase)[:,:,None])
        pos,v=travel(source.reshape(-1,3).repeat(t.shape[1],axis=0),wind.reshape(-1,3),t.ravel())
        p=pos.reshape((*t.shape,3))
        v=v.reshape(p.shape)
        drift=(.04+.29*kick)*source[:,:,:2]
        p[:,:,:2]+=drift*t[:,:,None]**2
        v[:,:,:2]+=drift*t[:,:,None]*2.
        # 遮熱板・地面に達する前から圧力低下によって噴流が水滴に分裂。
        span=self.life+.082*wiggle
        separate=value_noise((n-164.-self.delay-30.*t)/4.)*value_noise((span-t)*7.)
        separate*=value_noise((p[:,:,2]-.062)*4.)
        separate*=value_noise((np.linalg.norm(p[:,:,:2],axis=2)-7.1)*1.43)
        core=self.scale*(1.181-.95*t+.526*np.sin(44.*clock+self.phase)*np.minimum(t,.6))
        width=core*separate*wetness*(1.-.41*kick)
        def norm(x):
            return x/np.maximum(.000001,np.linalg.norm(x,axis=-1))[:,:,None]
        f=norm(v)
        a=norm(np.cross(f,np.array([.12,.6,1.])))
        b=np.cross(a,f)
        angle=self.cross+(.32*self.phase+2.3*clock)[...,None]
        rays=np.cos(angle)[...,None]*a[:,:,None,:]+np.sin(angle)[...,None]*b[:,:,None,:]
        pts=p[:,:,None,:]+rays*width[:,:,None,None]
        return pts.reshape(-1,3)

    def update(self,n):
        if n<=164 or n>=318:
            self.obj.hide_render=self.obj.hide_viewport=True
            return 0
        self.obj.hide_render=self.obj.hide_viewport=False
        v=30.*(self.mesh(n+.5)-self.mesh(n-.5))
        animate(self.obj,n,self.mesh(n),v)
        return len(self.ports)

class Flood:
    """吐出口から扇状に拡散する水膜。床との衝突で浅い波に崩れ、排炎が外向きに流す。"""
    def __init__(self,sc,pad):
        m,s,out=material('Aerated water')
        p=s.node('BsdfPrincipled')
        xyz=s.node('TexCoord',object=pad).outputs['Object']
        time=self.time=s.value('Pressurisation',0.)
        advect=s.plus(xyz,s.scale((2.,-3.5,4.7),time))
        texture=s.noise(advect,6.45,4,.724,.632)
        bubble=s.noise(advect,29.,3,.595)
        foam=s.range(s.add(texture,s.mul(.537,bubble)),.702,.911)
        bump=s.node('Bump')
        s.set(bump,Height=s.add(texture,s.mul(.51,bubble)),Strength=.54,Distance=.011)
        s.set(p,Base_Color=s.mix(foam,(.309,.586,.736),(.947,.983,1.)),IOR=1.333,
              Coat_Weight=.22,Coat_Roughness=.076,Roughness=s.range(foam,.11,.85,.084,.253),
              Transmission_Weight=s.range(foam,.04,.98,.55,.11),Normal=bump.outputs[0])
        scatter=s.node('BsdfTranslucent',(.673,.878,1.)).outputs[0]
        milk=s.node('MixShader',s.range(foam,.01,.92,.19,.47),p.outputs[0],scatter).outputs[0]
        veil=s.node('MixShader',s.range(foam,.04,.97,.61,.092),milk,s.node('BsdfTransparent').outputs[0])
        s.out(out,'Surface',veil.outputs[0])
        # 扇の中央は配管と同軸。散水口での幅は管径以内。
        self.source=OUTLETS[:,None,None,:3]
        self.air=OUTLETS[:,None,None,3:].copy()
        self.front=np.zeros((len(self.air),1,1))
        self.front[6:8]=1.
        self.air[[2,3],0,0,2]*=1.218
        self.air[[4,5],0,0,2]*=.834
        count=len(self.air)
        self.phase=np.random.default_rng(11987).uniform(0.,6.28,(count,1,1))
        nu,nv=121,27
        self.t=np.linspace(0.,1.764,nu)[None,:,None]
        self.w=np.linspace(-1.,1.,nv)[None,None,:]
        f=self.air.copy()
        f[...,2]=0.
        self.flat=f/np.linalg.norm(f,axis=3)[...,None]
        self.cross=np.cross(self.flat,[0.,0.,1.])
        ids=np.arange(count*nu*nv).reshape(count,nu,nv)
        i=ids[:,:-1,:-1]
        faces=np.stack([i,i+1,i+nv+1,i+nv],axis=-1).reshape(-1,4)
        me=bpy.data.meshes.new('Fan pattern')
        me.from_pydata([(0.,0.,0.)]*ids.size,[],faces.tolist())
        me.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
        me.update()
        self.obj=build(sc,pad,'Breakup of fan jets',me,m)

    def mesh(self,n):
        q=wet(n)
        t,w=self.t,self.w
        widening=value_noise((n-165.-30.*t)*.197)
        t=np.minimum(t,max(.0,n-165.)/30.)
        u=n/30.-t
        load=curve(n,241.,21.)
        fringe=np.sin(w*11.86+u*12.3+self.phase)
        tear=np.cos(w*34.41-u*22.54+self.phase)*np.sin(w*19.1+u*40.51)
        tendril=np.sin(w*5.1+self.phase+u*17.52)
        breakers=fringe*.61+tear*.33+tendril*.71
        coherent=1.-.717*self.front
        depth=t*(1.+(.038*fringe+.026*tendril)*coherent)
        decay=.69
        arc=(1.-np.exp(-decay*depth))/decay
        fan=(w*(1.553+.217*fringe)+.136*tear)*(1.-.744*self.front)
        v=self.air*(.16+.84*q)
        v=v*(1.+coherent*(.057*breakers-.096*w*w))[...,None]+self.cross*fan[...,None]
        gust=(.024+load*.364)*depth**2
        p=self.source+v*arc[...,None]
        p[...,:2]+=gust[...,None]*self.source[...,:2]
        p[...,2]-=9.81*(depth-arc)/decay
        # 変形のたびに接地を再計算。運動中の薄い泡の先端だけを跳ね返す。
        high=p[...,2].copy()
        hit=value_noise((.138-high)*3.1)
        bounce=np.exp(-np.maximum(.0,-high)*3.61)
        p[...,2]=np.maximum(.026,high)+hit*(.048+.213*bounce)*(.782+.484*breakers)
        p[...,:2]+=hit[...,None]*self.flat[...,:2]*(.371+.191*tear)[...,None]
        # 機体の中と排炎路の縁に着く流れは砕けて飛沫と蒸気へ移る。
        edge=value_noise((np.linalg.norm(p[...,:2],axis=-1)-7.537)*1.72)
        torn=value_noise((1.43+.366*self.front+.132*breakers-.81*load-depth)*4.18)
        span=arc*.177+(.063+.038*tendril)*(1.+.58*depth)
        blades=(span*breakers*coherent+.13*w)*widening*q*edge*torn
        p+=self.cross*blades[...,None]
        # 密な水膜の有効区間外は幅をゼロとし、孤立ポリゴンを残さない。
        radius=np.clip((np.abs(w)-.493)*1.846,0.,1.)
        attenuation=1.-radius*value_noise((depth-.13)*1.8)*value_noise((tear+.17)*1.6)
        mask=widening*edge*torn*q*attenuation*(1.-.46*load)
        centre=p[:,:,p.shape[2]//2:p.shape[2]//2+1]
        p=centre+mask[...,None]*(p-centre)
        return p.reshape(-1,3)

    def update(self,n):
        obj=self.obj
        obj.hide_viewport=obj.hide_render=not 165<n<318
        if obj.hide_render:
            return
        self.time.default_value=n/30.
        animate(obj,n,self.mesh(n),30.*(self.mesh(n+.5)-self.mesh(n-.5)))
