"""煙、低温の蒸気、噴流の体積材。散乱と燃焼を別の項として扱う。"""
from math import sin,cos
import json
import hashlib
from functools import partial
import bpy
from mathutils import Vector,Quaternion
from boil_grid import TILES,directory
from materials import material
from flight import curve,key
from camera_path import linear
from projection import UP
from sound_water import Quench
from liftoff import PORTS,thrust

WHITE=(.95,.983,1.)
MIST=(.711,.81,.89)


def pressure(s,field,detail,object_,scale):
    p=s.node('TexCoord',object=object_).outputs['Object']
    if scale>10.:
        p=s.vec('MULTIPLY',p,(2.43,2.43,.76))
    clock=s.value('Flow time',0.)
    moved=s.plus(p,s.node('CombineXYZ',s.mul(clock,-1.4),s.mul(clock,.84),
                           s.mul(clock,scale)).outputs[0])
    wind=s.noise(moved,.76,detail,.57,.13)
    return clock,wind,s.mul(field,s.range(wind,.12,.91,.48,1.23))


def phase(name,anchor):
    m,s,out=material('Pressure • '+name)
    sigma=s.node('Attribute',attribute_name='density').outputs['Fac']
    hot=s.node('Attribute',attribute_name='mixing').outputs['Fac']
    vol=s.node('VolumePrincipled')
    vol.inputs['Density Attribute'].default_value=''
    s.out(out,'Volume',vol.outputs[0])
    info=s.node('ObjectInfo')
    life=info.outputs['Alpha']
    tint=info.outputs['Color']
    rate=s.value('Mass flow',1.)
    factor=s.mul(rate,life)
    gain=s.value('Radiance',0.)
    clock=None
    if name=='fuel':
        clock,wind,layer=pressure(s,sigma,3,anchor,36.)
        p=s.node('TexCoord',object=anchor).outputs['Object']
        z=s.node('SeparateXYZ',p).outputs['Z']
        shift=s.add(z,s.mul(clock,21.))
        wave=s.add(.816,s.mul(.184,s.calc('COSINE',s.mul(shift,1.61))))
        fringe=s.mul(s.range(wind,.491,.68),s.mul(.16,sigma))
        brilliance=s.mul(hot,s.mul(wave,s.range(wind,.41,.63,.039,1.347)))
        temperature=s.range(s.add(brilliance,s.mul(.039,sigma)),.027,1.083,1370.,4210.)
        color=s.node('Blackbody',temperature).outputs[0]
        emission=s.mul(s.add(brilliance,fringe),s.mul(factor,gain))
        s.set(vol,Color=(.015,.009,.006),Density=s.mul(layer,s.mul(factor,.931)),Anisotropy=.26,
              Emission_Color=color,Emission_Strength=emission)
    elif name=='runoff':
        clock,wind,layer=pressure(s,sigma,4,anchor,4.11)
        fluff=s.range(wind,.315,.659,.147,1.237)
        s.set(vol,Color=tint,Density=s.mul(s.mul(layer,factor),fluff),Anisotropy=.194)
    elif name=='purge':
        clock,wind,layer=pressure(s,sigma,3,anchor,5.3)
        s.set(vol,Color=tint,Density=s.mul(layer,factor),Anisotropy=.25)
    return m,rate,gain,clock


def light(sc,parent,name,rgb,r,loc):
    data=bpy.data.lights.new(name,'POINT')
    data.color=rgb
    data.energy=0.
    data.shadow_soft_size=r
    o=bpy.data.objects.new(name,data)
    sc.collection.objects.link(o)
    o.parent=parent
    o.location=loc
    return o


class Cells:
    def __init__(self,sc,anchor,offset=0):
        self.sc=sc
        self.offset=offset
        self.anchor=anchor
        self.grids={}
        self.shaders={}
        self.inputs=[]
        self.files=[]
        self.list=[]
        self.summary={}
        self.shapes=[]
        for title in TILES:
            path=directory()/(title+'.vdb')
            meta=path.with_suffix('.json')
            info=json.loads(meta.read_text())
            if hashlib.sha256(path.read_bytes()).hexdigest()!=info['sha256']:
                raise ValueError('噴流のボクセルに変更')
            self.inputs.extend((path,meta))
            self.files.append(path)
            self.shapes.append(Vector(info['shape']))

    def spawn(self,name,kind,parent,first,last,mechanism,tint,prefix):
        tag=(name,kind)
        if name not in self.shaders:
            self.shaders[name]=phase(name,self.anchor)
        if tag not in self.grids:
            volume=bpy.data.volumes.new(prefix+' • '+TILES[kind])
            volume.filepath=str(self.files[kind])
            volume.render.space='WORLD'
            volume.render.step_size={'fuel':1.38,'runoff':1.24,'purge':1.16}[name]
            volume.grids.load()
            if not {'density','mixing'}.issubset({g.name for g in volume.grids}):
                raise ValueError(tag)
            volume.materials.append(self.shaders[name][0])
            self.grids[tag]=volume
        o=bpy.data.objects.new(prefix,self.grids[tag])
        self.sc.collection.objects.link(o)
        o.rotation_mode='QUATERNION'
        o.parent=parent
        o.color=(*tint,1.)
        o.visible_diffuse=False
        # 物体空間の密度を保持しながら局所グリッドを移流する。すべての時刻の
        # シャッターで位置と回転と膨張を同時に評価する。
        lo=max(first-2,self.offset-2)
        hi=min(last+3,self.offset+(52 if self.offset else 364))
        sh=self.shapes[kind]
        for f in range(lo,hi+1,2):
            loc,q,radii,a=mechanism(f)
            key(o,f-self.offset,location=loc,rotation_quaternion=q,
                scale=tuple(2*max(.01,u)/v for u,v in zip(radii,sh)))
        linear(o)
        self.list.append((o,first,last,mechanism,tint,name))

    def update(self,n,strength):
        counts={}
        for name,(m,s,g,c) in self.shaders.items():
            s.default_value,g.default_value=strength[name]
            if c:
                c.default_value=n/30.
        active={}
        for o,a,b,fn,tint,kind in self.list:
            alpha=fn(n)[-1] if a<=n<=b else 0.
            off=alpha<=.00005 or strength[kind][0]<=.00005
            if o.hide_render!=off:
                o.hide_viewport=o.hide_render=off
            if not off:
                o.color=(*tint,min(1.,alpha))
                counts[kind]=counts.get(kind,0)+1
                active[o.name]=round(alpha,5)
        return dict(active=counts,off=len(self.list)-len(active),
                    weights=hashlib.sha256(json.dumps(active,sort_keys=True).encode()).hexdigest())


def jet(i,n):
    begin=240.+((i+1)//2)*.732
    t=curve(n,begin,5.)
    under=curve(n,302.,32.)
    length=1.4+(11.6-7.2*under+.34*sin(i+n*.48)+.58*cos(i*2.+n*.224))*t
    x,y=PORTS[i]
    return ((x,y,1.02-.5*length),Quaternion(UP,i*1.94+.214*sin(n*.22+i)),
            (2.128,2.128,length*.5),curve(n,begin,2.18))


def vent(i,n):
    x,y,z,target,spread,depth,begin,life=i
    u=n-begin
    yaw=target+.075*cos(u*.103)+.12*sin(u*.061)
    flat=Vector((cos(yaw),sin(yaw),0.))
    flow=flat*(depth*(.83+.085*sin(.123*u)))+Vector((1.61,0.,-depth*.689))
    p=Vector((x,y,z))+flow*.48
    q=(-flow).to_track_quat('Z','Y')@Quaternion(UP,n*.022)
    radius=spread*(.88+.09*cos(u*.105))
    intensity=.88+.096*sin(u*.212+.8*x)
    return p,q,(radius,radius*.92,.52*flow.length),intensity*curve(u,0.,14.)*(1.-curve(u,life-28.,28.))


def billow(index,n):
    """噴射を偏向した溝の手前側。排気へ巻き込まれながら外へ流れる水蒸気。"""
    side,start,seed=index
    t=(n-start)/30.
    x=side*(2.11+9.38*t+seed*.615)
    height=.53+.97*t+.42*sin(3.11*t+seed*.75)
    p=Vector((x,8.36+1.34*t+.284*sin(3.656*t+seed),height))
    q=Quaternion(UP,side*.21*sin(t*2.14+seed))@Quaternion((0.,1.,0.),side*(1.84*t+.47*seed))
    r=1.718+1.31*t
    radii=(r*1.437,r*.911,r*.713)
    weight=curve(n,start,9.)*(1.-curve(n,start+26,17))*(1.-curve(n,297.,17.))
    return p,q,radii,weight


class Ignition:
    def __init__(self,sc,cape):
        self.cells=c=Cells(sc,cape.hero)
        self.water=Quench(sc,cape.root)
        self.cells.inputs.extend(self.water.inputs)
        self.fires=[]
        for i,(x,y) in enumerate(PORTS):
            c.spawn('fuel',4,cape.hero,240,352,partial(jet,i),WHITE,'Combustion chamber')
            self.fires.append(light(sc,cape.hero,'F-1 radiation',(1.,.445,.151),1.81,(x,y,-1.6)))
        self.trench=light(sc,cape.root,'Deflector blaze',(1.,.25,.043),3.3,(.1,-.4,-2.2))
        self.spill=[light(sc,cape.root,'Portable flood',(.478,.693,1.),2.46,(x,2.3,3.85))
                    for x in (-13.27,13.27)]
        self.fill=[light(sc,cape.root,'Reflected work light',(.49,.737,1.),2.18,(x,11.61,3.43))
                   for x in (-7.613,7.411)]
        self.kickers=[light(sc,cape.root,'Ground bounce',(1.,.347,.104),3.51,(x,-.4,1.4))
                      for x in (-7.3,7.3)]
        for i,first in enumerate((242,245,255,262,273,276,287,290)):
            side=1. if i%2==0 else -1.
            c.spawn('runoff',(0,3,1)[i%3],cape.root,first,min(first+43,314),
                    partial(billow,(side,first,i%5)),(.811,.883,.974),'Flash steam')
        for item in [(-4.21,-5.,26.,-2.11,4.53,14.,37,159),
                     (6.31,-2.08,31.,-.42,5.1,13.,57,166),
                     (-5.86,2.81,14.7,2.75,3.83,12.,83,155),
                     (-4.85,-4.61,6.4,-1.9,3.9,8.9,126,134),
                     (4.9,4.54,7.6,.45,3.87,8.1,144,123)]:
            c.spawn('purge',5,cape.root,item[-2],sum(item[-2:]),partial(vent,item),MIST,'Cryogenic purge')

    def update(self,n):
        hot=thrust(n)*(1.-curve(n,338,14))
        for i,o in enumerate(self.fires):
            spark=curve(n,240.+((i+1)//2)*.732,2.63)*(1.-curve(n,243.,6.))
            o.data.energy=(hot*4100.+spark*4100.)*(1.+.072*cos(.82*n+i))
        back=hot*(1.-curve(n,292,40))
        self.trench.data.energy=11300*back
        for i,o in enumerate(self.kickers):
            o.data.energy=5200*back*(1.+.094*sin(i+n*.841))
        for o in self.spill:
            o.data.energy=3310.*curve(n,53,109)*(1.-curve(n,276,48))
        for o in self.fill:
            o.data.energy=715.*curve(n,171.,47.)*(1.-curve(n,287.,26.))
        stages=self.cells.update(n,dict(fuel=(hot,3.95+.41*curve(n,314.,11.)),purge=(1.181,0.),
                                        runoff=(1.685,0.)))
        stages['thrust']=hot
        stages['quench']=self.water.update(n)
        return stages
