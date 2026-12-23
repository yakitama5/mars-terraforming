"""既存の推力構造に近接用の表面と配管継手を付加する。"""
from math import pi,sin,cos
import bpy
from mathutils import Vector
from materials import Shader,material
from workshop import drive
from skin_metal import minus,absval,wrap,relief
from flight import curve
from mobile import PipeRack


def shader(m):
    s=Shader(m.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    return s,p


def damp(s,v):
    field=s.noise(s.vec('MULTIPLY',v,(1.4,.961,1.64)),.83,6,.65,.17)
    grain=s.noise(v,46.,3,.6)
    film=s.add(field,s.mul(grain,.167))
    phase=s.value('Time under deluge',0.)
    strength=s.mul(phase,s.range(film,.37,.731))
    return phase,strength,grain


def deck(cape):
    o=cape.sc.objects['Pad_DeckTop']
    s,p=shader(o.active_material)
    v=s.node('TexCoord',object=cape.root).outputs['Object']
    x,y,z=s.node('SeparateXYZ',v).outputs[:3]
    radius=s.vec('DISTANCE',v,(0.,0.,0.))
    edge=s.calc('MINIMUM',wrap(s,x,3.65),wrap(s,y,3.65))
    chip=s.noise(v,31.,3,.64)
    witness=s.add(edge,s.mul(.025,chip))
    joint=s.range(witness,.021,.039,1.,0.)
    wettime,cover,fine=damp(s,v)
    puddle=s.mul(cover,s.range(radius,13.,29.,1.,0.))
    grit=s.noise(v,4.139,5,.619)
    r=s.add(absval(s,minus(s,radius,10.851)),s.mul(chip,.02))
    paint=s.mul(s.range(r,.061,.123,1.,0.),s.range(fine,.31,.56))
    color=drive(p,'Base Color')
    gloss=drive(p,'Roughness')
    base=s.mix(s.range(grit,.18,.74,.12,.37),color,(.069,.063,.056))
    base=s.mix(paint,base,(.582,.338,.018))
    base=s.mix(joint,base,(.019,.018,.019))
    lod=s.value('Pad proximity',0.)
    s.set(p,Base_Color=s.mix(lod,color,s.mix(puddle,base,s.scale(base,.33))),
          Coat_Weight=puddle,Coat_Roughness=s.range(fine,.23,.73,.018,.059),
          Roughness=s.mix(puddle,gloss,s.range(grit,.34,.664,.033,.216)))
    normal=drive(p,'Normal') if p.inputs['Normal'].links else None
    drop=s.add(s.mul(chip,.142),s.mul(fine,.162))
    relief(s,p,minus(s,drop,joint),s.mul(lod,.54),.017,normal)
    return wettime,lod


def fairing(cape,m):
    s,p=shader(m)
    v=s.node('TexCoord',object=cape.hero).outputs['Object']
    x,y,z=s.node('SeparateXYZ',v).outputs[:3]
    radius=s.vec('DISTANCE',v,s.node('CombineXYZ',0.,0.,z).outputs[0])
    major=s.calc('MAXIMUM',absval(s,x),absval(s,y))
    long=wrap(s,s.add(major,.549),1.186)
    across=wrap(s,s.add(z,.61),1.7)
    joint=s.calc('MINIMUM',long,across)
    groove=s.range(joint,.006,.025,1.,0.)
    inset=s.calc('MINIMUM',s.add(absval(s,minus(s,long,.072)),wrap(s,z,.177)),
                 s.add(absval(s,minus(s,across,.071)),wrap(s,major,.186)))
    rivet=s.range(inset,.014,.041,1.,0.)
    panel=s.mul(s.range(radius,6.62,6.97),s.range(z,13.8,14.37,1.,0.))
    # 補強板と熱遮蔽材の取り合い。側面の境界は外周角ではなく実寸。
    stream=s.noise(s.vec('MULTIPLY',v,(6.,6.,.56)),2.12,4,.61,.11)
    oxide=s.noise(v,1.7,6,.685,.21)
    tint=s.range(s.add(oxide,s.mul(.29,stream)),.51,.82,.049,.86)
    color=drive(p,'Base Color')
    rough=drive(p,'Roughness')
    al=s.mix(tint,(.487,.502,.538),(.132,.11,.098))
    surface=s.mix(.56,al,color)
    cap=s.range(z,4.04,5.55,.75,0.)
    band=s.range(absval(s,minus(s,major,12.66)),.32,.394,1.,0.)
    stripe=s.mix(band,surface,(.064,.063,.067))
    riveted=s.mix(groove,stripe,(.016,.019,.022))
    plate=s.mix(rivet,riveted,(.425,.401,.324))
    heat=s.mix(cap,plate,(.046,.029,.019))
    phase=s.value('Close texture',0.)
    weight=s.mul(phase,panel)
    # 結露の流れに沿って氷の厚みと途切れを変える。点火後に下端から剥離。
    melt=s.value('Defrost',0.)
    cold=s.add(s.mul(.357,oxide),s.mul(1.075,stream))
    frostline=s.add(6.97,s.add(s.mul(-3.76,stream),s.mul(4.7,melt)))
    crystals=s.noise(v,71.4,3,.681)
    ice=s.range(s.add(cold,s.mul(.135,crystals)),.719,1.145,.048,.434)
    frost=s.mul(phase,s.mul(s.range(minus(s,z,frostline),0.,2.18),ice))
    frost=s.mul(frost,s.range(radius,6.78,8.6,1.,0.))
    base=color
    shine=s.range(stream,.26,.82,.21,.484)
    spec=s.range(s.noise(v,38.,3,.62),.52,.71)
    drops=s.mul(phase,s.mul(s.add(s.mul(.42,spec),.58),s.range(stream,.21,.64)))
    coat=s.mix(drops,s.mix(weight,base,heat),s.scale(s.mix(weight,base,heat),.709))
    pigment=s.mix(s.range(z,14.,32.),(.372,.433,.501),(.748,.81,.911))
    s.set(p,Base_Color=s.mix(frost,coat,pigment),
          Roughness=s.mix(frost,s.mix(drops,s.mix(weight,rough,shine),.092),.672),
          Metallic=s.mix(frost,s.mix(weight,drive(p,'Metallic'),.569),.021),
          Coat_Weight=s.mul(drops,.834))
    face=s.mul(weight,minus(s,s.mul(.42,rivet),groove))
    h=s.add(face,s.add(s.mul(.172,drops),s.mul(frost,s.add(.34,s.mul(.29,crystals)))))
    relief(s,p,h,.69,.027,drive(p,'Normal'))
    return phase,melt


def burnish(mat):
    s,p=shader(mat)
    v=s.node('TexCoord').outputs['Object']
    x,y,z=s.node('SeparateXYZ',v).outputs[:3]
    a=s.calc('ARCTAN2',x,y)
    grime=s.noise(s.vec('MULTIPLY',v,(4.,4.,.312)),4.536,5,.637,.201)
    angle=s.mul(a,60.)
    slot=s.range(s.calc('COSINE',angle),.69,.91)
    phase=s.value('Exhaust heat',0.)
    patina=s.mix(grime,(.053,.061,.088),(.287,.171,.094))
    color=drive(p,'Base Color')
    crack=s.range(grime,.47,.792,.084,.736)
    zones=s.range(z,.06,2.86,.91,.04)
    amount=s.mul(phase,zones)
    rim=s.mul(slot,s.range(z,.09,.236,1.,0.))
    base=s.mix(s.mul(.6,crack),color,patina)
    s.set(p,Base_Color=s.mix(amount,color,s.mix(rim,base,(.068,.043,.032))),
          Emission_Color=(1.,.193,.018),Emission_Strength=s.mul(amount,s.mul(crack,.465)))
    return phase


def trim(sc):
    # 既存の四角いフェアリング上端を胴径へすぼめる。遠景ではScene 4の頂点位置。
    for side in (-1,1):
        obj=sc.objects['Section 1 '+str(side)]
        obj.shape_key_add(name='Wide')
        t=obj.shape_key_add(name='Machined shroud')
        for p in t.data:
            x,y,z=p.co
            r=max(abs(x),abs(y))
            a=0 if abs(x)>abs(y) else 1
            if abs(r-6.825)<.01 and abs(z-12.5)<.01:
                p.co[a]*=.782
                p.co[1-a]*=.671
            elif abs(r-10.1)<.01 and z<7.:
                p.co[a]*=.939
                p.co[1-a]*=.75
        for n,phase in [(26,0.),(95,1.)]:
            t.value=phase
            t.keyframe_insert('value',frame=n)
        # 斜光の縁が切れない最小限の面取り。
        bevel=obj.modifiers.new('Rolled edge','BEVEL')
        bevel.segments=3
        bevel.width=.038
        bevel.angle_limit=.62
        bevel.harden_normals=True
        yield bevel


def locking(sc,rack):
    m,s,out=material('Worn locking shoe')
    p=s.node('BsdfPrincipled')
    s.out(out,'Surface',p.outputs[0])
    v=s.node('TexCoord').outputs['Object']
    x,y,z=s.node('SeparateXYZ',v).outputs[:3]
    wear=s.noise(v,3.84,6,.617,.114)
    chipping=s.noise(v,42.,3,.651)
    warning=s.calc('COSINE',s.mul(8.1,s.add(x,s.mul(z,.65))))
    scratch=s.range(s.add(wear,s.mul(.252,chipping)),.62,.79)
    diagonal=s.mix(s.range(warning,-.05,.07),(.024,.019,.022),(.716,.301,.026))
    stripe=s.mul(s.range(x,.35,.43),s.range(x,1.47,1.51,1.,0.))
    dye=s.mix(stripe,(.175,.16,.137),diagonal)
    base=s.mix(scratch,dye,(.049,.026,.019))
    s.set(p,Base_Color=base,Roughness=s.range(wear,.32,.67,.24,.56),Metallic=.617)
    relief(s,p,s.mul(scratch,chipping),.42,.015)
    for i in range(4):
        jaw=sc.objects[f'Pad_Clamp_{i}1']
        jaw.active_material=m
        chamfer=jaw.modifiers.new('Cast edge','BEVEL')
        chamfer.segments=4
        chamfer.width=.092
        chamfer.harden_normals=True
        def link(k,r,*pts):
            rack.spline(k,r,*pts,parent=jaw)
        for sign in (-1,1):
            y=.619*sign
            for z in (-.246,.236):
                link('Cold rolled',.045,(-1.598,y,z),(1.66,y,z))
            for x in (-1.522,-1.13,-.662,-.19,.281,1.591):
                link('Return',.105,(x,y,0.),(x,y*1.115,0.))
                link('Cold rolled',.060,(x,y*1.115,0.),(x,y*1.149,0.))
            link('Return',.076,(-.94,y,.0),(-.94,y*1.21,.093),(-1.26,y*1.29,.148),
                 (-1.78,y*1.21,.098),(-1.88,y*.85,.0),(-1.74,y*.52,.0))
        link('Return',.287,(1.63,0.,0.),(1.884,0.,0.))
        link('Cold rolled',.174,(1.87,0.,0.),(2.18,0.,0.))
        link('Return',.277,(2.162,0.,-.006),(2.47,0.,-.006))
        link('Manifold',.183,(2.41,0.,.076),(2.41,0.,.32872))


def tubes(cape,rack):
    # 高圧管と冷却帯は既存の口金の座標で成形。中空部は塞がない。
    for o in cape.ports:
        for i in range(24):
            a=i*pi/12
            c,d=cos(a),sin(a)
            pt=lambda r,h:(r*c,r*d,h)
            mount=[pt(r,z) for r,z in [(2.405,.24),(2.299,.697),(1.939,1.604),
                                      (1.499,2.703),(1.146,3.46),(1.45,3.92),(1.42,4.36)]]
            rack.spline('Return',.028,*mount,parent=o)
            if i%3==0:
                rack.spline('Manifold',.075,pt(1.89,1.94),pt(1.8,2.28),pt(1.72,2.95),
                            pt(1.69,3.44),pt(1.92,3.76),pt(1.94,4.3),parent=o)
                rack.spline('Cold rolled',.12,pt(1.77,2.54),pt(1.756,2.63),parent=o)
                rack.spline('Cold rolled',.098,pt(1.68,3.32),pt(1.68,3.42),parent=o)
            rack.spline('Cold rolled',.052,pt(2.446,.29),pt(2.41,.426),parent=o)
            rack.spline('Return',.068,pt(2.474,.045),pt(2.576,.045),parent=o)
    from spray import OUTLETS
    for source in OUTLETS:
        p=Vector(source[:3])
        v=Vector(source[3:]).normalized()
        sign=1 if p.x>0 else -1
        rear=p-.59*v
        foot=Vector((sign*8.78,p.y,.73)) if p.z>1. else Vector((p.x,p.y,.28))
        rack.spline('Manifold',.138,foot,((rear.x+foot.x)*.5,p.y,.71),rear,p)
        rack.spline('Cold rolled',.21,p-.38*v,p-.307*v)
        rack.spline('Return',.172,p-.098*v,p+.035*v)


class Hardware:
    def __init__(self,cape):
        sc=cape.sc
        self.back,self.proximity=deck(cape)
        self.skins=[fairing(cape,m) for m in list(sc.objects['Section 1 1'].data.materials)[:3]]
        self.heat=burnish(sc.objects['Inconel wall'].active_material)
        self.taper=list(trim(sc))
        rack=PipeRack(sc,cape.root)
        locking(sc,rack)
        tubes(cape,rack)
        self.detail=rack.new

    def update(self,n):
        q=curve(n,51,77)
        self.proximity.default_value=q
        self.back.default_value=curve(n,161,72)
        self.heat.default_value=curve(n,240,12)
        for pinch,melt in self.skins:
            pinch.default_value=q
            melt.default_value=curve(n,243.,54.)
        for bevel in self.taper:
            bevel.width=.038*q
        count=0
        for o in self.detail:
            visible=(n>87 and n<345 and
                     (n<316 or o.parent.name.startswith('F1 port')))
            if o.hide_render==visible:
                o.hide_render=o.hide_viewport=not visible
            count+=int(visible)
        return count
