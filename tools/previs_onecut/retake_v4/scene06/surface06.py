"""観測座標、日光、表層と飛砂。観測範囲外でも鏡・影・間接光を残す。"""
import bpy,eva,lunar_stage,regolith,moon_path,look
from mathutils import Quaternion,Vector,Matrix
from materials import material,Shader
from rig06 import bake,write_keys
from eject06 import *
from transfer03 import array_hash
POWER=7.247
def powder(root):
    m,s,out=material('Fine lunar fines')
    p=s.node('BsdfPrincipled')
    u=s.node('TexCoord',object=root).outputs['Object']
    zone=s.noise(u,3.81,5,.625,.34)
    spots=s.noise(u,28.6,5,.69,.29)
    pores=s.noise(u,227.,4,.634,.19)
    fine=s.noise(u,1562.,3,.582,.162)
    grit=s.noise(u,5248.,2,.53)
    band=s.range(s.add(s.mul(.64,zone),s.mul(.36,spots)),.31,.71)
    exposed=s.range(s.add(s.mul(.63,spots),s.mul(.37,pores)),.326,.628)
    albedo=s.mix(band,(.240,.238,.233),(.475,.449,.418))
    reflect=s.range(s.add(s.mul(.71,fine),s.mul(.29,grit)),.317,.712,.79,1.21)
    cavity=s.range(pores,.245,.54,.61,1.09)
    worn=s.node('Attribute',attribute_name='Disrupted soil').outputs['Fac']
    banding=s.noise(u,71.3,5,.673,.55)
    local=s.range(s.add(s.mul(.35,pores),s.mul(.65,banding)),.366,.651,.622,1.16)
    soil=s.scale(albedo,s.mul(local,s.mul(s.mul(reflect,cavity),s.add(1.,worn))))
    normal=None
    for wave,d,gain in [(spots,.00042,.11),(pores,.000133,.19),(fine,.000108,.5),(grit,.000052,.67)]:
        q=s.node('Bump')
        s.set(q,Height=wave,Distance=d*S,Strength=s.mul(gain,s.range(exposed,.0,.97,.43,1.07)))
        if normal:s.out(q,'Normal',normal)
        normal=q.outputs[0]
    s.set(p,Base_Color=soil,Roughness=s.range(exposed,.12,.82,.94,.78),IOR=1.28,Specular_IOR_Level=.012,Normal=normal,Metallic=0.)
    s.out(out,'Surface',p.outputs[0])
    return m
def grit(air):
    m,s,out=material('Ballistic agglomerates'if air else 'Surface agglomerates')
    p=s.node('BsdfPrincipled')
    island=s.node('NewGeometry').outputs['Random Per Island']
    if air:lo,hi=(.168,.164,.157),(.884,.857,.817)
    else:lo,hi=(.189,.186,.173),(.471,.45,.420)
    rock=s.mix(s.range(island,.084,.899),lo,hi)
    s.set(p,Base_Color=rock,Roughness=s.range(island,.227,.967,.935,.781),IOR=1.337,Specular_IOR_Level=.196,Metallic=0.)
    s.out(out,'Surface',p.outputs[0])
    return m
def profile(ob):
    ks=ob.data.shape_keys
    t=np.arange(93*8,145*8+1)/8
    write_keys(ks,[(ks.key_blocks[1],'value',[press(f)for f in t])],t)
def scatter(sc,root,ground):
    grains=np.load(DIR/'clumps.npy');x,y,r=grains.T
    noise=np.random.default_rng(19690720)
    import breccia
    # 既存の小塊の一部をより暗い粉の集団に寄せる。半径と個数は変えない。
    fine=np.flatnonzero((r<.00030)&(np.hypot(x,y)<.31))
    fine=noise.choice(fine,int(.48*len(fine)),replace=False)
    host=np.flatnonzero((r>.00063)&(np.hypot(x,y)<.29))
    parent=noise.choice(host,len(fine))
    theta=noise.uniform(0,2*pi,len(fine))
    dist=r[parent]+noise.exponential(.00235,len(fine))
    x[fine]=x[parent]+dist*np.cos(theta)
    y[fine]=y[parent]+dist*np.sin(theta)
    p,faces=breccia.split(noise,r,0)
    p=regolith.rotate(p,noise.uniform(0,2*pi,len(p)))
    p[:,:,2]*=noise.uniform(1.19,1.88,(len(p),1))
    p=breccia.settle(noise,p,ground,x,y)
    obj=regolith.attach(sc,root,regolith.geometry('Fines',p.reshape(-1,3),faces,grit(False)),'Compressed agglomerates')
    obj.shape_key_add(name='Fine crust')
    k=obj.shape_key_add(name='Soil response')
    p[:,:,2]+=(ground.sample(x,y,True)-ground.sample(x,y))[:,None]
    k.data.foreach_set('co',p.astype('f').ravel())
    profile(obj)
    return obj
class Debris:
    def __init__(self,sc,root,ground):
        self.c=c=Cloud(ground)
        self.items=[]
        rng=np.random.default_rng(15022069)
        mat=grit(True)
        self.previous=None
        for i in range(3):
            mask=np.flatnonzero(c.level==i)
            geom,faces=regolith.grains(rng,c.size[mask])
            geom[:,:,2]*=(c.edge[mask]/np.maximum(.000001,-geom[:,:,2].min(1)))[:,None]
            pos=self.coords(mask,geom,c.state(192))
            o=regolith.attach(sc,root,regolith.geometry('Free fall',pos,faces,mat),'Ballistic '+str(i))
            for name in ('Centre','Open','Close'):o.shape_key_add(name=name,from_mix=False)
            self.items.append((o,mask,geom))
    @staticmethod
    def coords(idx,d,states):
        xyz,yaw,ok=states
        v=xyz[idx,None,:]+regolith.rotate(d,yaw[idx])
        v[~ok[idx]]=xyz[idx[~ok[idx]],None,:]
        return v.reshape(-1,3).astype('f')
    def show(self,t,mode):
        count=self.c.count(t)
        early=t+.25<self.c.born.min()
        idle=t-.25>self.c.stop.max()
        exposure=[t,t-.25,t+.25]
        sample=([self.c.state(192.)]*3 if idle else [self.c.state(f)for f in exposure])if not early else []
        signatures=[]
        for i,(obj,idx,geom)in enumerate(self.items):
            obj.hide_render=obj.hide_viewport=bool(early or mode=='nodust'or(mode=='fine'and i==2))
            obj.visible_shadow=mode!='flat'
            if obj.hide_render:continue
            keys=obj.data.shape_keys
            if not idle or self.previous!='idle':
                for j,state in enumerate(sample):
                    pos=self.coords(idx,geom,state)
                    if j==0:obj.data.vertices.foreach_set('co',pos.ravel())
                    keys.key_blocks[j].data.foreach_set('co',pos.ravel())
                obj.data.update()
            signatures.append([array_hash(self.coords(idx,geom,state))for state in sample]if not idle else [array_hash(self.coords(idx,geom,sample[0]))]*3)
            write_keys(keys,[(keys.key_blocks[1],'value',[1.,0.,0.]),(keys.key_blocks[2],'value',[0.,0.,1.])],[t-.25,t,t+.25])
        self.previous='idle'if idle and mode not in ('nodust','fine')else 'live'
        return dict(count=count,sha=signatures,idle=bool(idle))
def caked(obj,shaft):
    # 足首、裾、竿に薄く残る細粉。Generated 座標なので移動時も表面上で泳がない。
    s=Shader(obj.data.materials[0].node_tree)
    bsdf=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    bottom=s.node('TexCoord').outputs['Generated']
    z=s.node('SeparateXYZ',bottom).outputs[2]
    clustered=s.noise(bottom,34.,4,.71,.147)
    fleck=s.noise(bottom,379.,3,.61,.103)
    patina=s.mul(s.range(z,.011,.149,1.,0.),s.range(s.add(s.mul(.65,clustered),s.mul(.35,fleck)),.317,.645,.047,.94))
    control=s.value('Retained fines',0.)
    amount=s.mul(control,patina)
    old=bsdf.inputs['Base Color'].links[0].from_socket
    s.set(bsdf,Base_Color=s.mix(amount,old,(.217,.208,.193)))
    for t in range(93,165):
        value=.64*step(t,94,99)+.24*step(t,125,145)if shaft else .27+.26*step(t,101,129)+.06*step(t,141,163)
        control.default_value=value
        control.keyframe_insert('default_value',frame=t)
    from camera_path import linear
    linear(s.tree)
def hide_arm(body,which):
    # 診断専用。局所の影の所有者を分けるため当該腕だけを依存グラフから外す。
    keys={g.index for g in body.vertex_groups if any(which+k in g.name for k in ('Arm','ForeArm','Hand'))}
    ids=[v.index for v in body.data.vertices if sum(m.weight for m in v.groups if m.group in keys)>.5]
    group=body.vertex_groups.new(name='Solo shadow control')
    group.add(ids,1.,'REPLACE')
    mod=body.modifiers.new('Solo shadow control','MASK')
    mod.vertex_group=group.name
    mod.invert_vertex_group=True
    return mod
class Mare:
    def __init__(self,sc,soil):
        self.sc=sc
        self.info,self.flag,self.rays,self.paths=bake(sc,soil)
        root=self.root=regolith.attach(sc,None,None,'Selenographic datum')
        root.scale=(S,S,S)
        root.rotation_mode='QUATERNION'
        root.rotation_quaternion=spin=Quaternion((1.,0.,0.,0.))
        lunar_stage.SUN=moon_path.SUN=tuple(sun())
        light=self.light=sc.objects['Lunar noon']
        light.rotation_euler=Vector(sun()).to_track_quat('-Z','Y').to_euler()
        light.data.energy=POWER
        light.data.angle=rad(.53)
        light.data.color=(1.,.988,.966)
        earth=self.earth=sc.objects['Distant Earth']
        lunar_stage.earth_light(earth,spin)
        sc.world=lunar_stage.galaxy(spin,**lunar_stage.ENV)
        lm=self.lm=sc.objects['LM']
        lm.location=(*lunar_stage.LM,.017)
        me=sc.objects['Strut 1'].data
        p=eva.raw(me);u=np.clip((p[:,0]-.83)/.40,0.,1.)
        p[:,2]+=.14*(u*u*(3.-2.*u))*(p[:,2]<.16)
        me.vertices.foreach_set('co',p.ravel());me.update()
        for item in [light,earth,lm,*[sc.objects[k]for k in eva.CREW]]:item.parent=root
        field=self.field=Floor()
        orig=regolith.powder;regolith.powder=powder
        self.terrain=regolith.terrain(sc,root,field)
        regolith.powder=orig
        self.core,=[o for o in self.terrain if o.data.shape_keys]
        profile(self.core)
        self.small=scatter(sc,root,field)
        self.rocks=regolith.rocks(sc,root,field,[o for o in sc.objects if o.name.startswith('Basalt ')])
        for o in self.rocks:
            if np.hypot(*o.location[:2])<.62+max(o.scale):o.hide_render=o.hide_viewport=True
        self.debris=Debris(sc,root,field)
        for o in root.children_recursive:
            for slot in o.material_slots:
                if slot.material:slot.material.cycles.emission_sampling='NONE'
        sc.view_layers[0].update()
        self.body=sc.objects[eva.BODY];self.arm=sc.objects['Armature'];self.head=sc.objects[eva.HEAD]
        self.post=sc.objects[eva.POST];self.glass=sc.objects[eva.GLASS];self.shell=sc.objects[eva.SHELL]
        caked(self.flag,True);caked(self.body,False)
        self.mask=None
        self.lights=[o.name for o in sc.objects if o.type=='LIGHT'and not o.hide_render]
        print('VERIFIED surface',len(self.terrain),len(self.rocks),self.lights,flush=True)
        assert self.lights==['Lunar noon'],self.lights
    def update(self,t,mode):
        sc=self.sc
        material=self.debris.show(t,mode)
        if self.mask is not None:
            self.body.modifiers.remove(self.mask)
            self.mask=None
            self.body.vertex_groups.remove(self.body.vertex_groups['Solo shadow control'])
        if mode in ('left','right'):self.mask=hide_arm(self.body,mode.title())
        self.body.visible_shadow=mode!='noarms'
        self.flag.visible_shadow=mode!='nopost'
        self.flag.visible_glossy=mode!='plain'
        self.earth.visible_glossy=mode!='sky'
        self.body.visible_glossy=mode!='suit'
        for item in [*self.terrain,self.small,*self.rocks]:item.visible_glossy=mode!='ground'
        for item,_,_ in self.debris.items:item.visible_glossy=mode!='ground'
        for o in self.lm.children_recursive:o.visible_glossy=mode!='nolander'
        sc.frame_set(int(t));sc.view_layers[0].update()
        graph=sc.view_layers[0].depsgraph
        sig={}
        for ob in (self.glass,self.body,self.flag,self.core):
            current=ob.evaluated_get(graph)
            sig[ob.name]=dict(world=mat(current.matrix_world),geometry=array_hash(eva.raw(current.data)))
        return dict(geometry=sig,dust=material,lights=self.lights,sun=self.light.data.energy,
            press=self.core.data.shape_keys.key_blocks[1].value,sky=self.sc.world.name)
