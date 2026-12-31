"""望遠鏡の窓。擦れた敷石と、面を粗く割った縦の石材。"""
import numpy as np
from mathutils import Vector
import stage as s
import craft as c


def tablet(origin=Vector((0.,0.,0.)), turn=0.,wood=None):
    c.box("Writing tablet", origin-Vector((0.,0.,.00367)), (.396,.247,.00686),
          wood or c.wood(dark=.64), bevel=.0011, roll=turn)


def quarried(wall=False):
    m,bs,q = s.pigment("Pietra • chisel" if wall else "Pietra • sill")
    p = s.vec(m,'MULTIPLY',q,(1.31,.76,1.15) if wall else (1.,1.,1.))
    n = s.noise(m,p,7.8,5.,.71,.31)
    bedding = s.vec(m,'MULTIPLY',p,(.94,1.06,1.8) if wall else (.76,1.29,1.))
    shift = s.vec(m,'MULTIPLY',n,(.151,.162,.179))
    seams = s.noise(m,s.vec(m,'ADD',bedding,shift),4.4,6.,.69,.61)
    fissure = s.mathnode(m,'ABSOLUTE',s.mathnode(m,'SUBTRACT',seams,.43))
    broken = s.ramp(m,fissure,[(.001,(.36,)*3),(.009,(.68,)*3),(.03,(.86,)*3),(.112,(1.,)*3)])
    quartz = s.noise(m,p,81.7,4.,.58,.41)
    pits = s.noise(m,p,436.,3.,.52,.04)
    field = s.mathnode(m,"MULTIPLY_ADD",quartz,.30,s.mathnode(m,"MULTIPLY",n,.494))
    silica = s.mathnode(m,"MULTIPLY_ADD",pits,.21,field)
    gray = s.ramp(m,silica,[
        (.19,(.018,.013,.009)),(.359,(.048,.036,.026)),
        (.493,(.109,.086,.061)),(.514,(.128,.104,.077)),
        (.598,(.184,.155,.116)),(.736,(.32,.282,.204))])
    base = s.vec(m,"MULTIPLY",gray,broken)
    if not wall:
        # 3〜8mmの化石片。その周囲に鉄分を含む細い層と水の染み込んだ孔が集まる。
        deformed = s.vec(m,"ADD",p,s.vec(m,"MULTIPLY",quartz,(.006,.007,.005)))
        chert = s.node(m,"TexVoronoi")
        chert.voronoi_dimensions = '3D'
        chert.feature = 'F1'
        s.feed(m,chert,"Vector",deformed)
        s.feed(m,chert,"Scale",115.)
        grain = chert.outputs["Distance"]
        pitch = s.mathnode(m,"MULTIPLY_ADD",pits,.59,grain)
        pore = s.ramp(m,pitch,[(.0,(.11,)*3),(.392,(.23,)*3),(.499,(.76,)*3),
            (.541,(1.21,)*3),(.641,(.95,)*3),(.79,(1.,)*3)])
        accent = s.noise(m,s.vec(m,"MULTIPLY",p,(1.21,.73,1.)),189.,2.,.63,.29)
        shell = s.ramp(m,accent,[(.17,(.293,.276,.222)),(.33,(.577,.55,.53)),
            (.492,(.83,.854,.878)),(.57,(1.13,1.21,1.24)),(.685,(2.24,2.23,2.21)),(.72,(3.13,)*3)])
        aggregate = s.vec(m,"MULTIPLY",pore,shell)
        aggregate = s.vec(m,"ADD",s.vec(m,"MULTIPLY",aggregate,(.449,)*3),(.453,.448,.417))
        # 木の台と石の隙間には煤がたまり、空からの反射も鈍くなる。
        occlusion = s.node(m,'AmbientOcclusion',samples=6)
        s.feed(m,occlusion,'Distance',.018)
        contact = s.ramp(m,occlusion.outputs["AO"],[(.18,(.131,)*3),
                         (.52,(.329,)*3),(.87,(.836,)*3),(1.,(1.,)*3)])
        base = s.vec(m,"MULTIPLY",s.vec(m,"MULTIPLY",base,aggregate),contact)
    # 開いた割れ目と、隣の層に残った白い石英の筋。窓台で研がれた粒よりも大きい。
    grain = (1.1,.358,.573) if wall else (.896,1.267,.537)
    q=s.vec(m,"MULTIPLY",q,grain)
    r=s.noise(m,q,11.,5.,.55,.39)
    r=s.mathnode(m,"MULTIPLY_ADD",quartz,.114,r)
    crack=s.noise(m,s.vec(m,"ADD",q,s.vec(m,"MULTIPLY",r,(.064,.089,.097))),5.29,3.,.538,.314)
    veins=s.ramp(m,crack,[(.1,(.66,.598,.562)),(.335,(.769,.734,.682)),
                 (.406,(.893,.885,.884)),(.448,(1.047,1.073,1.119)),
                 (.463,(1.196,1.206,1.217)),(.47,(1.491,1.484,1.476)),
                 (.48,(.254,.236,.224)),(.485,(.183,.167,.142)),
                 (.491,(.528,.547,.578)),(.556,(.924,.928,.937)),(.79,(1.037,1.074,1.119))])
    s.feed(m,bs,"Base Color",s.vec(m,"MULTIPLY",base,veins))
    stain = s.noise(m,p,21.,7.,.68,.27)
    if not wall:
        stain=s.mathnode(m,"MULTIPLY_ADD",stain,.59,s.mathnode(m,"MULTIPLY",pore,.175))
    s.feed(m,bs,"Roughness",s.mathnode(m,"MULTIPLY_ADD",stain,.48,.417 if wall else .297))
    # 毛穴よりも割れ目と鑿の起伏を強くし、手擦れのつく水平面の光沢を残す。
    tooth = s.vec(m,"MULTIPLY",p,(1.,.9,3.71) if wall else (.98,1.23,1.83))
    tool = s.noise(m,tooth,28.,5.,.59,.22)
    scars = s.mathnode(m,"MULTIPLY_ADD",tool,.32,s.mathnode(m,'MULTIPLY',broken,.34))
    press = s.mathnode(m,"MULTIPLY_ADD",quartz,.648,scars)
    if not wall:
        press = s.mathnode(m,"MULTIPLY_ADD",pore,.318,press)
        press = s.mathnode(m,"MULTIPLY_ADD",accent,.285,press)
    press = s.mathnode(m,"MULTIPLY_ADD",veins,.477,press)
    s.bump(m,bs,s.mathnode(m,"MULTIPLY_ADD",pits,.162,press),
           .0066 if wall else .0041,.78 if wall else .81)
    return m


def dressed(name, loc, span, mat, seed, bevel):
    # 面と面との境に不規則な欠けを作る。内接直方体までの距離で六面を一緒に丸める。
    rng=np.random.default_rng(seed)
    h=np.array(span)/2.
    steps=[np.unique(np.r_[np.linspace(-q,q,max(5,round(q*194.))),
                         -q+bevel*np.array([.31,.65,1.,1.6]),
                         q-bevel*np.array([.31,.65,1.,1.6])]) for q in h]
    shape=list(map(len,steps))
    identity=np.full(shape,-1,'i')
    open_faces=[]
    for axis in range(3):
        for sign in (0,1):
            u,v=(axis+1)%3,(axis+2)%3
            a,b=np.mgrid[:shape[u],:shape[v]]
            points=np.stack((a*0+(shape[axis]-1)*sign,a,b))
            index=tuple(np.roll(points,axis,axis=0))
            identity[index]=0
            open_faces.append((index,sign))
    surface=np.where(identity==0)
    identity[surface]=np.arange(len(surface[0]))
    coord=np.stack([axis[t] for axis,t in zip(steps,surface,strict=True)],-1)
    faces=[]
    for index,sign in open_faces:
        f=identity[index]
        cells=np.stack((f[:-1,:-1],f[1:,:-1],f[1:,1:],f[:-1,1:]),-1).reshape(-1,4)
        faces.extend((cells if sign else cells[:,::-1]).tolist())
    soft=np.zeros(len(coord))
    for scale in (54.,113.,176.,372.):
        soft+=np.sin(coord@rng.normal(0.,scale,3)+rng.uniform(0.,6.28))*.184
    radius=bevel*(1.+np.clip(soft,-.56,.67))[:,None]
    base=np.clip(coord,-h+radius,h-radius)
    d=coord-base
    vertices=base+d*radius/np.linalg.norm(d,axis=1,keepdims=True)
    vert=vertices+(coord/h)*soft[:,None]*min(.00146,bevel*.23)
    # 同じ石材の別々の面から切り出す。目地をまたいで同じ割れ目を反復させない。
    offset=rng.uniform(-1.9,1.9,3)
    obj=c.mesh(name,(vert+offset).tolist(),faces,mat,smooth=True)
    obj.location=Vector(loc)-Vector(offset)
    return obj


def build():
    top=quarried()
    c.box("Ledge", (0.,.268,-.061), (2.16,1.255,.122),top,bevel=.011)
    dressed("Coping",(0.,.827,.014),(2.,.141,.028),top,77,.0059)
    rock=quarried(True)
    for i in range(4):
        dressed("Quoin",(-.80+.003*(i%2),.260,.11+i*.231),
                (.456,.612,.228),rock,570+i,.013)
    grout=s.pigment("Lime mortar",(.038,.028,.017),0.,.86)[0]
    c.box("Lime",(-.805,.26,.48),(.437,.595,.96),grout,bevel=.0008)
