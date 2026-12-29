"""測光前の合成用配列とハッセルブラッド調の粒子。FとLは各GPU OIDN、Tは生の光群。"""
from stunt06 import *
GAIN=2**.29
def film(t,w,h,variant='main'):
    G=G0+t
    y,x=np.ogrid[-1:1:h*1j,-1:1:w*1j]
    edge=1-.032*(x*x+.78*y*y)**2
    u=min(max((t+20)/36,0),1)
    response=u**3*(10-15*u+6*u*u)*(1-step(t,324,420))
    if variant=='ordinary':response=0
    sigma=0. if variant=='bare'else .016+.006*response
    k=.109*response
    z=np.random.default_rng(G).normal(0.,1.,(h,w))
    z=(z+k*sum(np.roll(z,j,axis=i)for i in (0,1)for j in (-1,1)))/math.sqrt(1+4*k*k)
    return edge+sigma*z,dict(clock=G,mix=response,sigma=sigma,coefficient=k,std=float(z.std()*sigma),horizontal=float(np.mean(z[:,1:]*z[:,:-1])),vertical=float(np.mean(z[1:]*z[:-1])))
def transmission(T,t,samples):
    # 測定の標本数に応じたfloat32加算幅を目安に全チャンネル一律に安全側を取る。
    # 光群の計算全体がこの幅に入るとの保証ではない。空の実測対照は恒等。
    gamma=samples*2.**-24/(1.-samples*2.**-24)
    return T if t==29 else T*np.float32(1.-gamma)
def beam(atm,t,control):
    if not control and 10<=t<=20:return HOME/('beam128'if atm.name=='atmosphere01'else 'proxy64')
    return atm
def source(atm,t,raw=False,control=False):
    px=atm/f'front/{t:04}.npz';tx=beam(atm,t,control)/f'screen/{t:04}.npz'
    cold=read(px.with_suffix('.json'));hot=read(tx.with_suffix('.json'))
    assert cold['state']==hot['state']
    assert cold['linear']['npz']==sha(px)and hot['linear']['npz']==sha(tx)
    ghost=px.with_suffix('.npy')
    assert sha(ghost)==cold['linear']['ghost_file']
    current=read(atm/f'probe/{t:04}.check')if (atm/f'probe/{t:04}.check').exists()else cold['state']
    assert current==cold['state']
    with np.load(px)as d:F=d['combined'][:,:,:3]
    with np.load(tx)as d:T=d['T']
    flare=np.load(ghost)[::-1,:,:3]
    limit=np.exp(-2.04*current['front']['actual_depth']*(1.-np.array([.095,.073,.067])))
    used=transmission(T,t,hot["samples"])
    assert np.isfinite(T).all()and T.min()>=0 and used.max()<=1 and np.all(used<=limit*1.00001+.00000001)
    if t==29:assert not F.any()and not flare.any()and (T==1).all()
    ids=dict(samples=hot['samples'],gamma=hot['samples']*2.**-24/(1.-hot['samples']*2.**-24)if t!=29 else 0.,front=cold['linear']['npz'],screen=hot['linear']['npz'],ghost=cold['linear']['ghost_file'])
    return F,(T if raw else used),flare,ids
class Sensor:
    def __init__(self,sc,atm):
        import bpy,look
        self.sc=sc;self.atm=atm
        self.w,self.h=w,h=sc.render.resolution_x,sc.render.resolution_y
        look.optics(sc)
        tree=sc.compositing_node_group
        nodes=tree.nodes
        self.sensor=next(n.image for n in nodes if n.type=='IMAGE')
        glare=next(n for n in nodes if n.type=='GLARE')
        grain=next(n for n in nodes if n.bl_idname=='ShaderNodeMix')
        def mix(key,v1,v2):
            m=nodes.new('ShaderNodeMix')
            m.data_type='RGBA'
            m.blend_type=key
            m.inputs[0].default_value=1.
            for i,v in enumerate((v1,v2)):
                if isinstance(v,float):m.inputs[6+i].default_value=(v,v,v,1)
                else:tree.links.new(v,m.inputs[6+i])
            return m.outputs[2]
        def image(name):
            p=nodes.new('CompositorNodeImage')
            p.image=bpy.data.images.new(name,width=w,height=h,float_buffer=True)
            return p.image,p.outputs[0]
        self.front,F=image('F + internal scattering')
        self.transmission,T=image('Transmission')
        L=glare.inputs[0].links[0].from_socket
        base=mix('ADD',F,mix('MULTIPLY',T,mix('MULTIPLY',L,GAIN)))
        tree.links.new(base,glare.inputs[0])
        tree.links.new(mix('MULTIPLY',glare.outputs[0],1./GAIN),grain.inputs[6])
    def update(self,t,mode):
        from transfer03 import array_hash
        field,meta=film(t,self.w,self.h,mode)
        plane=np.ones((self.h,self.w,4),'f')
        def push(image,value):
            plane[:,:,:3]=value
            image.pixels.foreach_set(plane.ravel());image.update()
            return array_hash(plane)
        meta['hash']=push(self.sensor,field[:,:,None])
        if t<=29 and mode!='lunar':
            f,tr,g,ids=source(self.atm,t,mode=="raw",mode=="oldT")
            F=(f+g)[::-1];T=tr[::-1]
            assert mode in ('ordinary','bare')or meta['hash']==read(self.atm/f'front/{t:04}.json')['state']['film']['hash']
        else:
            F,T,ids=0.,1.,{}
        return dict(film=meta,F=push(self.front,F),T=push(self.transmission,T),identity=ids,gain=GAIN)
