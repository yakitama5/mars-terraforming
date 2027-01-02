"""磨き布と右手。布芯をつまむ親指と、表面を押す二指の接触を作る。"""
from math import sin,cos

import numpy as np

from clock9 import ease
import stage as s
from bench.hand import build_hand


RUB = {
    "index": ((3.9,8.1,11.68,8.16),(0.,14.4,26.4,7.86),(-9.6,19.2,46.6,9.07),(-42.1,33.8,60.8,10.93)),
    "middle": ((.1,-8.94,11.76,8.33),(-.88,-6.16,29.1,8.34),(-17.3,-2.9,50.2,9.61),(-52.6,17.5,61.6,10.79)),
    "ring": ((-27.3,-14.3,14.9,7.56),(-19.4,-22.1,26.17,7.43),(-28.1,-18.9,47.6,8.69),(-62.1,2.03,56.9,10.13)),
    "little": ((-43.7,-21.2,19.6,6.43),(-36.1,-29.3,28.5,6.59),(-45.1,-31.,43.4,7.73),(-73.,-11.1,50.8,9.27)),
    "thumb": ((-13.68,21.86,16.5,9.47),(-37.1,37.3,21.2,9.68),(-55.9,58.9,30.6,11.26),(-86.1,72.7,47.6,15.26)),
}
CUTICLES = {
    "index": (1.,-.37,.085), "middle": (1.,-.447,.18), "ring": (.747,-.739,.12),
    "little": (.554,-.823,.0), "thumb": (.411,.584,-.714),
}
BASE = (
    ((-41.6,33.8,60.8,11.),(-64.,53.1,63.2,14.),(-104.,104.,76.,17.4)),
    ((-53.,17.5,61.6,11.),(-72.,38.,64.,14.),(-101.,86.6,77.,18.3),(-125.,109.,86.,16.7)),
    ((-62.1,2.,56.9,10.),(-83.3,23.9,60.9,14.),(-118.,82.,81.,19.),(-132.,108.,85.,18.4)),
    ((-73.,-11.,50.8,9.),(-94.,22.,53.,13.),(-128.,72.,76.,15.),(-141.,97.,80.,16.)),
    ((-55.,58.9,30.6,11.),(-73.,63.1,41.,14.),(-96.,91.,63.,18.5)),
    ((-61.,55.1,36.,11.),(-59.,52.,51.,11.),(-49.,38.,58.,10.)),
    ((-76.,23.5,44.,11.),(-95.,53.,53.,13.),(-122.,92.,68.,14.5)),
    ((-72.,39.,49.,12.),(-91.,66.,54.,15.),(-112.,92.,71.,19.)),
)


def linen():
    m,bs,p = s.pigment("Linen • burl, flax and polishing grit",rough=.893)
    a = s.noise(m,s.vec(m,'MULTIPLY',p,(1.,.11,.71)),1486.,2.3,.52,.0)
    b = s.noise(m,s.vec(m,'MULTIPLY',p,(.13,1.,.93)),1746.,2.4,.591,.0)
    weave = s.mathnode(m,'MULTIPLY_ADD',a,.567,s.mathnode(m,'MULTIPLY',b,.451))
    age = s.noise(m,p,48.,4.,.631,.291)
    tint = s.ramp(m,s.mathnode(m,'MULTIPLY_ADD',weave,.465,s.mathnode(m,'MULTIPLY',age,.536)),
                  [(.259,(.184,.129,.078)),(.396,(.388,.288,.17)),(.55,(.626,.496,.313)),
                   (.639,(.759,.655,.452)),(.834,(.836,.763,.632))])
    # 折り返した布の端を湿った色に落とし、白い砥粉に重なっても層を残す。
    seam=s.channel(m,'Attribute',attribute_name='wet_hem',port=2)
    stain=s.mathnode(m,'MULTIPLY_ADD',age,.47,.541)
    shadow=s.vec(m,'MULTIPLY',(.315,.336,.383),s.mathnode(m,'MULTIPLY',seam,stain))
    # 指の腹が布に埋まる箇所の傍に、麻の繊維に噛み込んだ白い砥粉が残る。
    wet=s.vec(m,'MULTIPLY',tint,s.vec(m,'SUBTRACT',(1.,1.,1.),shadow))
    powder=s.noise(m,s.vec(m,'MULTIPLY',p,(1.,2.53,.96)),102.,4.96,.587,.416)
    grit=s.ramp(m,powder,[(.41,(.0,)*3),(.509,(.03,)*3),(.576,(.315,)*3),(.732,(.476,)*3)])
    ivory=s.vec(m,'MULTIPLY',(.911,.859,.711),s.mathnode(m,'MULTIPLY_ADD',weave,.56,.57))
    flecks=s.vec(m,'MULTIPLY',s.vec(m,'SUBTRACT',ivory,wet),grit)
    # 麻布を折り返した端の細い織り筋は、光沢を抑えて乾いた砥と分ける。
    dye=s.channel(m,'Attribute',attribute_name='selvage',port=2)
    stripe=s.vec(m,'SUBTRACT',(1.,1.,1.),s.vec(m,'MULTIPLY',(.864,.795,.623),dye))
    # 湿った古い藍染と両端の織り筋を皿の粉から分ける。擦れた山には砥が残る。
    flax=s.vec(m,'MULTIPLY',wet,(.246,.526,.827))
    s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',s.vec(m,'ADD',flax,flecks),stripe))
    s.feed(m,bs,'Specular IOR Level',.108)
    s.feed(m,bs,'Sheen Weight',.234)
    # くぼみに反射する粉色の回り込み。積層の奥だけが黒く切れないようにする。
    s.feed(m,bs,'Subsurface Weight',.142)
    s.feed(m,bs,'Subsurface Scale',.00064)
    s.feed(m,bs,'Subsurface Radius',(1.,.866,.664))
    s.feed(m,bs,'Sheen Roughness',.962)
    s.bump(m,bs,weave,.000203,.462)
    return m


def pad(root,mat):
    # 厚くなった指の下で圧縮し、遊びのある端は下へ折れて凸面に沿う。
    u,v=np.meshgrid(np.linspace(-1.,1.,58),np.linspace(-1.,1.,49))
    edge=np.maximum(abs(u),abs(v))**4
    flap=np.maximum(-v,0.)**2
    corner=np.exp(-((u+.689)/.353)**2-((v-.857)/.427)**2)
    layers=[]
    for k in range(4):
        phase=.324*k
        x=.0251*u+.00057*k-.0021-.0031*np.sin(3.96*v+phase)*u**4
        x+=edge*(.000613*np.sin(24.*v+5.46*u)+.00043*np.cos(35.*u+17.*v))
        y=.0236*v+.00052*k-.0053*flap*np.exp(-((u+.169)/.47)**2)
        y+=edge*(.00231*np.cos(4.12*u+.707*v+phase)+.000529*np.sin(29.*u+3.*v))
        y+=.00372*corner
        # 手前左の耳だけを拡げ、圧のかかる折り返しは二指の間に残す。
        freed=np.clip((-v-.313)/.687,.0,1.)**2*np.clip((.506-u)/.859,.0,1.)
        x-=.0257*freed
        y-=.0188*freed
        ripple=.5+.5*np.cos(7.11*u+2.13*np.sin(3.1*u+1.7*v)+v*4.151+phase)
        z=.00031+.001027*k+.000181*k*edge+.00493*corner
        z+=edge*(.000757+.00186*ripple+.000586*np.cos(6.*v-7.*u+phase))
        z+=freed*(.00272+.00224*np.sin(10.1*u+phase))
        # 弱く巻いた前縁。端どうしを平行に揃えず一層ずつ浮かす。
        wing=np.maximum(.0,(-v-.24)/.76)**1.71
        x+=.00271*wing*np.sin(4.6*u+1.9*phase)
        y+=wing*(.00118*k-.00417+.00124*np.sin(9.4*u-2.53*phase))
        z+=wing*((.00183+.00034*k)*np.sin(8.1*u+.314*k)+.00305)
        # 一角を二指の間に立ち上げ、作業中も、持ち上げた際にも摘まみ続ける。
        # 原点より下の二層は親指側、上の二層は人差し指側を通る。
        normal=-.8*x+.6*y
        across=.6*x+.8*y
        fold=np.clip((normal-.0055)/.026,0.,1.)
        turn=np.clip((normal-.0055)/.010,0.,1.)
        fall=1.-turn*turn*(3.-2.*turn)
        ridge=.01349-.000814*(k-1.5)+.000318*np.sin(226.*across+.81)
        reach=.0055+.0069*(1.-np.exp(-3.8*fold))
        span=fall*reach+(1.-fall)*ridge
        delta=np.where(normal>.0055,span-normal,.0)
        x-=.8*delta
        y+=.6*delta
        lip=.002+.00074*k+(.0127-.00074*k)*fold
        lip+=.00059*np.cos(1.1*phase+216.*across)
        z=z*fall+(1.-fall)*lip
        # 反対の二隅だけ小さく畳む。中指が降りる側と親指が残る側に布が潜らない。
        fold_right=np.clip((u-.313)/.687,0.,1.)
        fold_right*=fold_right*(3.-2.*fold_right)
        retreat=fold_right*(.138+.862*np.abs(v)**1.71)
        x-=retreat*(.00477-.00083*v)
        y-=retreat*.00247*v
        z+=retreat*.00031
        # 摘んだ奥の角はそのままにし、中指の手前で布端が返る。外側の層ほど大きく回す。
        turn=np.clip((-y-.0178)/.00673,0.,1.64)
        near=np.clip((.019-np.abs(x-.0019))/.0092,.0,1.)
        near=near*near*(3.-2.*near)
        bend=(.00818-.000917*k)*near
        y+=near*(.00673*turn)-bend*np.sin(turn)
        z+=bend*(1.-np.cos(turn))
        ear=np.clip((-v-.589)/.411,.0,1.)**1.8*np.clip((.53-u)/.73,.0,1.)
        y-=.0073*ear
        x-=.00453*ear
        z+=ear*(.00578+.00452*np.cos(18.*u+phase))
        # 対向する押さえ指を避け、厚い四層の右耳を掌側へ折り込む。
        reach=np.maximum(x-.00836,.0)
        x-=reach-.00461*(1.-np.exp(-reach/.00461))
        z+=.00107*(1.-np.exp(-reach/.0064))**2
        rest=np.stack((x,y,z),axis=-1)
        ply=s.grid("Rag • loose hem",rest,mat,parent=root)
        edge_dye=np.clip((np.abs(v)-.63)/.31,.0,1.)*(.743+.179*np.cos(7.*u+1.3*phase))
        marker=ply.data.attributes.new('wet_hem','FLOAT','POINT')
        marker.data.foreach_set('value',np.ascontiguousarray(edge_dye,dtype='f').ravel())
        hem=ply.modifiers.new("Soft hem",'SOLIDIFY')
        hem.thickness=.000829
        hem.offset=.0
        layers.append({"Rest":rest})
        at=ply.data.attributes.new("selvage",'FLOAT','POINT')
        bands=np.maximum(np.exp(-((np.abs(v)-.698)/.096)**2),np.exp(-((np.abs(v)-.861)/.05)**2))
        at.data.foreach_set('value',np.ascontiguousarray(bands,dtype='f').ravel())
        ply.shape_key_add(name="Rest")
        def block(name,dx,dy,dz):
            a=ply.shape_key_add(name=name,from_mix=False)
            a.slider_min=-1.
            q=np.stack((x+dx,y+dy,z+dz),axis=-1)
            layers[-1][name]=q
            a.data.foreach_set('co',np.ascontiguousarray(q,dtype='f').ravel())
        edge*=fall
        corner*=fall
        # 二指の腹が乗る場所を厚い端から窪ませ、両側の布を柔らかく盛り上げる。
        fingers=np.exp(-((x-.0039)**2+(y-.0081)**2)/.000117)+np.exp(-(x*x+(y+.00894)**2)/.000104)
        loose=(1.-np.minimum(1.,fingers))*fall
        furrows=(.5+.5*np.cos(303.*y+132.*x+1.46*np.sin(338.*x)))**2
        depth=(.000374*k+(.00087+.000438*k)*furrows)*loose-.000105*k*fingers
        # 摩擦で押された手前の余りが、指の間から波形に逃げる。
        depth+=.00328*wing*loose*(.5+.5*np.cos(345.*x+72.*y+phase))
        # 押し切った段階で、外周へはみ出す麻の角が皿の内側で返る。
        # 層間の折り目を保ち、半径の短い向こう側や圧点は動かさない。
        tuck=np.clip((np.hypot(x,y)-.044)/.037,.0,1.)*np.clip((-v-.35)/.44,.0,1.)
        tuck=tuck*tuck*(3.-2.*tuck)
        return_z=tuck*(.00634+.00147*np.cos(9.*u+phase))
        block('Drape',.0014*corner+.00912*tuck,-.001*flap+.00977*tuck,
              -np.minimum(x*x+y*y,.00231)/.389-.00013*k*edge+depth+return_z)
        block('Tug',.00562*flap+.00142*corner,.00167*u*edge+.00087*wing,
              .000932*edge*np.sin(3.4*u+2.8*v)+.00368*wing*np.sin(5.*u+1.6*v))
        block('Loose',.00184*flap,-.00128*corner,-.01193*flap*(.84-.29*u)-.00358*edge)

    # 布の折り返しを表裏までつなぐ。四枚の端が別々に硬く見えないよう丸く巻く。
    for j in (0,1,2):
        turn=-1. if j!=1 else 1.
        row=0 if turn<0. else -1
        angle=np.linspace(0.,np.pi,11)[:,None,None]
        weight=.5-.5*np.cos(angle)
        for name,layer in layers[j].items():
            a,b=layer[row],layers[j+1][name][row]
            reach=.000958+.583*np.abs(b-a)[:,1]+.000317*np.sin(a[:,0]*463.)
            arc=a+(b-a)*weight
            arc[:,:,1]+=turn*np.sin(angle[:,:,0])*reach
            arc[:,:,2]+=.00021*np.sin(angle[:,:,0])*np.sin(612.*a[:,0]+j)
            if name=='Rest':
                seam=s.grid("Rag • loose turn",arc,mat,parent=root)
                marker=seam.data.attributes.new('wet_hem','FLOAT','POINT')
                marker.data.foreach_set('value',np.full(len(seam.data.vertices),.594,dtype='f'))
                seam.shape_key_add(name=name)
            else:
                key=seam.shape_key_add(name=name,from_mix=False)
                key.slider_min=-1.
                key.data.foreach_set('co',np.ascontiguousarray(arc,dtype='f').ravel())


def animate_pads(base,g):
    pressing=ease(1887.,1901.,g)-ease(1949.,1961.,g)
    lift=(ease(1866.,1877.,g)-ease(1883.,1900.,g)+
          ease(1949.,1964.,g)-ease(1973.,1986.,g))
    drag=pressing*(.668*sin(.311*(g-1902.))+.139*cos(.471*g))+.411*lift*sin(.331*g)
    # 提げた布端は指より遅れ、磨きでは指の進む向きと逆に引かれる。
    from bench.action import polishing
    u=polishing(g-.46)[0].x-polishing(g+.46)[0].x
    transfer=ease(1901.,1912.,g)-ease(1947.,1954.,g)
    drag+=(.92*max(-1.,min(1.,u/.0076))-drag)*transfer
    for item in base.children:
        if not item.name.startswith("Rag • loose"):
            continue
        for name,value in (('Drape',pressing),('Tug',drag),('Loose',lift)):
            shape=item.data.shape_keys.key_blocks[name]
            shape.value=value
            s.key(shape,g,'value')


def build_rubbing(base,draft):
    pad(base, linen())
    return build_hand(base,draft,RUB,BASE,CUTICLES)
