"""圧延板、着氷、F-1の再生冷却管と溶接跡。全て機体の局所座標。"""
import math
from materials import material,Shader
import bpy


def minus(s,a,b):
    return s.calc('SUBTRACT',a,b)


def absval(s,a):
    return s.calc('ABSOLUTE',a)


def pack(s,x,y,z):
    return s.node('CombineXYZ',x,y,z).outputs[0]


def wrap(s,x,period):
    return s.calc('PINGPONG',x,period*.5)


def relief(s,bsdf,height,amount,distance,base=None):
    bump=s.node('Bump')
    s.set(bump,Strength=amount,Distance=distance,Height=height)
    if base is not None:
        s.set(bump,Normal=base)
    s.set(bsdf,Normal=bump.outputs[0])


def shell(name,albedo,pigment,metallicity):
    m,s,out=material(name)
    p=s.node('BsdfPrincipled')
    s.out(out,'Surface',p.outputs[0])
    v=s.node('TexCoord').outputs['Object']
    x,y,z=s.node('SeparateXYZ',v).outputs[:3]
    a=s.calc('ARCTAN2',x,y)
    circumference=s.mul(a,6.64)
    long_seam=wrap(s,circumference,math.tau*6.64/24)
    z_seam=wrap(s,z,3.8)
    gap=s.calc('MINIMUM',long_seam,z_seam)
    joint=s.range(gap,.004,.024,1.,0.)
    # 接合線の両脇に5cm間隔で打った留め具。
    dist=absval(s,minus(s,gap,.049))
    run=s.calc('MINIMUM',s.add(absval(s,minus(s,long_seam,.049)),wrap(s,z,.122)),
               s.add(absval(s,minus(s,z_seam,.049)),wrap(s,circumference,math.tau*6.64/336)))
    pin=s.range(run,.006,.022,1.,0.)
    rim=s.range(dist,.012,.046,1.,0.)
    drift=s.noise(s.vec('MULTIPLY',v,(1.,1.,.16)),4.83,6,.62,.12)
    pock=s.noise(v,119.,3,.53)
    ice=s.noise(v,1.14,5,.68,.31)
    # 酸化剤タンク、継ぎ目に残る霜と水滴。最下段には排炎の煤。
    top=minus(s,z,s.mul(ice,2.2))
    cold=s.mul(s.range(top,20.,21.4),s.range(top,39.,39.55,1.,0.))
    cold=s.add(cold,s.mul(s.range(top,46.,46.9),s.range(top,72.,73.28,1.,0.)))
    hoar=s.mul(cold,s.range(s.add(drift,s.mul(joint,.49)),.45,.79,.04,.51))
    heat=s.mul(s.range(z,4.,7.72,1.,0.),s.range(drift,.22,.87,.10,.81))
    streaks=s.mix(s.range(drift,.27,.72,.0,.18),albedo,(.205,.16,.125))
    plate=s.mix(s.mul(.52,joint),streaks,(.056,.048,.041))
    plate=s.mix(s.mul(.39,pin),plate,(.423,.40,.328))
    plate=s.mix(heat,plate,(.046,.036,.030))
    if name=='Spacecraft white':
        from rollmark import apply
        plate=apply(s,a,z,plate)
    pigment_layer=s.mix(hoar,plate,(.767,.81,.864)) if pigment else plate
    rough=s.add(s.range(drift,.17,.84,.229,.481),s.mul(.171,s.add(hoar,heat)))
    s.set(p,Base_Color=pigment_layer,Roughness=rough,Metallic=metallicity,
          Coat_Weight=.15 if pigment else .032,Coat_Roughness=.229)
    dents=s.add(s.mul(rim,.21),s.mul(pin,.94))
    h=s.add(minus(s,dents,joint),s.add(s.mul(.039,pock),s.mul(.19,hoar)))
    relief(s,p,h,.48,.0067)
    return m


def bell():
    m,s,out=material('Tempered nickel')
    p=s.node('BsdfPrincipled')
    s.out(out,'Surface',p.outputs[0])
    v=s.node('TexCoord').outputs['Object']
    x,y,z=s.node('SeparateXYZ',v).outputs[:3]
    angle=s.calc('ARCTAN2',x,y)
    cell=s.calc('COSINE',s.mul(180.,angle))
    tube=s.range(cell,-1.,1.,.14,1.)
    oxidation=s.noise(v,4.7,4,.68)
    brushed=s.noise(s.vec('MULTIPLY',v,(4.4,4.4,.16)),14.,4,.58,.21)
    bead=s.noise(v,76.,3,.67)
    burn=s.range(s.add(z,s.mul(.48,oxidation)),.1,2.33,1.,0.)
    alloy=s.mix(oxidation,(.26,.284,.339),(.136,.088,.052))
    toned=s.mix(s.mul(burn,.77),alloy,(.044,.030,.024))
    rib=s.mix(s.mul(.47,tube),toned,(.239,.229,.213))
    s.set(p,Base_Color=rib,Metallic=.88,
          Roughness=s.add(s.range(brushed,.23,.72,.20,.47),s.mul(.12,burn)),
          Anisotropic=.49)
    relief(s,p,s.add(tube,s.mul(bead,.064)),.72,.018)
    return m


def apparatus(mat,light):
    s=Shader(mat.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    def value(name,default):
        links=p.inputs[name].links
        return links[0].from_socket if links else default
    albedo=value('Base Color',(.36,.40,.46))
    v=s.node('TexCoord').outputs['Generated']
    x,y,z=s.node('SeparateXYZ',v).outputs[:3]
    pits=s.noise(v,327.,3,.57)
    coarse=s.noise(v,6.4,6,.69,.30)
    pitting=s.range(s.add(coarse,s.mul(.25,pits)),.703,.814)
    scratch=s.noise(s.vec('MULTIPLY',v,(1.,.12,5.2)),61.,4,.51,.49)
    chip=s.range(s.add(s.mul(.45,pitting),scratch),.769,.865,.02,.72)
    dirty=s.mix(s.mul(pitting,.361),albedo,(.14,.077,.035))
    color=s.mix(chip,dirty,(.087,.059,.043))
    metal=value('Metallic',.49)
    gloss=value('Roughness',.433)
    normal=value('Normal',None)
    if light:
        # 正面の凹んだ反射鏡を抽出。支柱の暗い焼付塗装は維持する。
        rad=s.vec('DISTANCE',pack(s,0.,s.mul(minus(s,y,.5),.652),z),(0.,0.,.70))
        bowl=s.mul(s.range(rad,.206,.226,1.,0.),s.range(x,.532,.654))
        lens=s.mul(s.range(rad,.063,.079,1.,0.),s.range(x,.588,.74))
        color=s.mix(bowl,color,(.59,.567,.518))
        gloss=s.mix(bowl,gloss,.169)
        metal=s.mix(bowl,metal,.89)
        s.set(p,Emission_Color=(1.,.668,.357),Emission_Strength=s.add(s.mul(.69,bowl),s.mul(29.,lens)))
    else:
        umber=s.range(coarse,.41,.876,.036,.49)
        side=s.range(z,.03,.27,1.,0.)
        color=s.mix(s.mul(umber,side),color,(.017,.011,.010))
        piston=s.mul(s.range(z,.706,.741),s.range(z,.81,.84,1.,0.))
        color=s.mix(piston,color,(.642,.621,.569))
        metal=s.add(.47,s.mul(.43,piston))
    s.set(p,Base_Color=color,Roughness=s.add(gloss,s.range(scratch,.23,.722,-.095,.145)),Metallic=metal)
    relief(s,p,s.add(s.mul(chip,.316),s.mul(.25,pits)),.23,.00191,normal)


def finish(sc):
    colors=[('Spacecraft white',(.722,.712,.68),True,.131),
          ('Roll pattern',(.018,.022,.033),True,.135),('Oxidized aluminium',(.40,.39,.37),False,.794),
          ('Service red',(.58,.038,.014),True,.135)]
    paint=[shell(*row) for row in colors]
    hot=bell()
    for obj in sc.objects:
        if obj.name.startswith('Section '):
            for i,mat in enumerate((paint[0],paint[1],paint[2],hot,paint[3])):
                obj.data.materials[i]=mat
        elif obj.name.startswith(('Bell rib','Inconel wall','Heat shield','Trench rim')):
            obj.data.materials[0]=hot if not obj.name.startswith('Trench') else paint[2]
    for k in ('pad_shoe','floodlight'):
        apparatus(sc.objects[k+' 0'].active_material,k=='floodlight')
