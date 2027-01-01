"""窓の迫石、器具の置き場所、後頭部の毛流と額の影。"""
from math import sin,cos,pi
from random import Random
from mathutils import Vector
import numpy as np

import craft as c
import stage as s
from bench.instruments import armillary,caliper
from bench.masonry import through
from bench.study import bottle,scroll
from people.elder import fibres,silver_coverage


def records(room):
    # 本の小口より少し先、指を休めて書き込むための右側の引出板。
    shelf=room.root
    c.box("Ledger • sliding leaf",(1.569,-.391,.887),(.142,.301,.014),
          room.timbers[1],shelf,.0024)
    c.box("Ledger • guide",(1.539,-.39,.865),(.139,.073,.032),
          room.timbers[2],shelf,.0016)
    caliper(room,(1.566,-.279,.894),-.066)
    brass=room.brass
    c.rod("Folio • pin",(1.618,-.484,.894),(1.618,-.484,.911),.01177,
          room.iron,shelf,.01215)
    c.rod("Folio • grip",(1.618,-.484,.91),(1.618,-.484,.916),.0143,brass,shelf,.01378)
    # 書架の隙間に、月を観測し記録するための球と小瓶を置く。
    armillary(room,(1.146,1.834,2.123),1.091)
    for k,x in enumerate((.744,.846)):
        bottle(room,(x,1.81,2.123),.037-.005*k,.164+.058*k,k)
    scroll(shelf,room.paper,(1.631,1.803,1.672),.317,.047,.057)
    scroll(shelf,room.paper,(1.663,1.801,1.766),.209,.036,-.043)
    c.box("Quire • rough oak",(1.632,1.77,1.668),(.396,.169,.007),
          room.timbers[1],shelf,.0012)
    power=s.light("Armillary • return","AREA",(1.,.679,.38),1.37,
                  (1.601,1.368,2.465),(1.167,1.791,2.275),(.264,.311))
    power.visible_glossy=False


def broken_edge(room):
    """細く欠けた縁を1つずつ削る。奥の目地が透けないよう芯の石の上に厚みを残す。"""
    rng=Random(9268)
    wall=room.arch
    for block in list(wall.children):
        if not block.name.startswith(('Jamb • limestone','Corner wall • block')):
            continue
        vs=[v.co.copy() for v in block.data.vertices]
        n=len(vs)//2
        if n!=4:
            continue
        face=vs[:n]
        mx=sum(p.x for p in face)*.25
        mz=sum(p.z for p in face)*.25
        mt=block.data.materials[0]
        shape=[]
        for a,b in zip(face,face[1:]+face[:1]):
            edge=b-a
            length=edge.length
            offset=Vector((-edge.z,0.,edge.x)).normalized()
            if length<.033:
                shape=[]
                break
            start=rng.uniform(.004,.019)
            count=max(6,int(length/.029))
            dent=rng.randrange(1,count)
            for k in range(count):
                part=start/length+(1.-start*2./length)*k/(count-1)
                chip=rng.uniform(.00056,.00482)
                if k==dent:chip+=rng.uniform(.0046,.0192)
                if abs(k-dent)==1:chip+=.00474
                w=a+part*edge+offset*chip
                shape.append((mx+(w.x-mx)*.987,mz+(w.z-mz)*.987))
        if shape:
            lo=min(p.y for p in face)+block.location.y
            stone=through("Spalled limestone",wall,shape,lo-rng.uniform(.0039,.0149),
                          lo+.009,mt,.0018)
            # 一枚ごとに加工面をわずかに傾け、側光の明暗をずらす。
            k1,k2=rng.uniform(-.023,.023),rng.uniform(-.018,.018)
            for v in stone.data.vertices[:len(shape)]:
                x,y,z=v.co
                v.co.y+=min(.004,(x-mx)*k1+(z-mz)*k2+rng.uniform(-.002,.002))
            stone.data.update()



def brow_tufts(actor,elder,tree):
    """眉頭へ短い立ち毛、眉尻に伏せた銀の房。既存の眉と同じ表情を追う。"""
    from people.elder import lift
    rng=Random(5321)
    mats=[]
    for j,value in enumerate((.058,.093,.142,.293,.443)):
        m,bs,_=s.pigment('Eyebrow • %d'%j,(1.23*value,.911*value,.685*value),rough=.644)
        s.feed(m,bs,'Sheen Weight',.283)
        s.feed(m,bs,'Specular IOR Level',.182)
        elder.brows.data.materials[j]=m
        mats.append(m)
    paths=[]
    for sign in (-1.,1.):
        for i in range(81):
            seed=rng.uniform(.011,.0578)
            arch=(seed-.034)/.024
            height=1.6022-.0057*arch*arch+.0027*arch+rng.gauss(.0,.00204)
            direction=(.0017-.0051*arch)+rng.gauss(.0,.002)
            edge=rng.uniform(.0047,.0097)
            for j in range(rng.randint(3,9)):
                x=seed+rng.gauss(0.,.00049)
                z=height+rng.gauss(0.,.00039)
                dx=edge+rng.gauss(0.,.00076)
                dz=direction+rng.gauss(.0,.00123)
                # 横顔の眉頭は鼻筋にかけて短く伏せる。長い房は目尻へ流す。
                inner=min(1.,max(.0,(.034-x)/.019))
                inner=inner*inner*(3.-2.*inner)
                rise=rng.uniform(.00083,.00228)*(1.-.391*inner)
                curl=rng.uniform(.0013,.00278)*(1.-.284*inner)
                dx*=1.-.232*inner
                dz*=1.-.12*inner
                pts=[]
                for t in np.linspace(.0,1.,9):
                    u=sign*(x+t*dx)
                    h=z+t*dz-t*t*curl
                    loc=tree.ray_cast((u,-.5,h),(0.,1.,0.))[0]
                    if loc is None:
                        break
                    pts.append((u,loc.y+.00019*(1.-t)**5-rise*sin(t*2.13),h))
                if len(pts)==9:
                    k=rng.choices(range(5),weights=(.156,.221,.205,.257,.161))[0]
                    paths.append((rng.uniform(.000059,.000112)*(1.-.21*inner),k,pts))
    extra=fibres('Eyebrow • lifted silver',paths,actor.face.root,mats)
    elder.keys.append(lift(extra))


def hairline(actor,tree,mats,draft):
    """Tripoの地肌と白髪の境界をまたぐ短毛を、皮膚の上で頭の曲面に沿わせる。"""
    from random import Random
    data=actor.body.data
    grey=silver_coverage(actor)
    # 原型の色から得た面ごとの被覆率を頂点で平均する。UVの左右で継ぎ目はずらさない。
    indices=np.empty(len(data.loops),'i')
    data.loops.foreach_get("vertex_index",indices)
    first=np.empty(len(data.polygons),'i')
    data.polygons.foreach_get("loop_start",first)
    count=np.diff(np.r_[first,len(indices)])
    values=np.bincount(indices,np.repeat(grey,count))/np.maximum(1,np.bincount(indices))
    value=values[indices]
    edge=(np.minimum.reduceat(value,first)<.58)&(np.maximum.reduceat(value,first)>.38)
    coords=np.empty((len(data.vertices),3),'f')
    data.vertices.foreach_get('co',coords.ravel())
    centers=np.add.reduceat(coords[indices],first,axis=0)/count[:,None]
    x,y,z=centers.T
    a=np.abs(x)
    rng=Random(89657)
    strands=[]
    for zone,site in [
            ("temple",(a>.067)&(z>1.536)&(z<=1.675)&(y<-.046)),
            ("hair",(z>1.675)&(y<-.046)),
            ("cheek",(a>.024)&(a<.086)&(y<-.042)&(z>1.489)&(z<1.553+.013*(a>.06))),
            ("whisker",(a>.009)&(a<=.035)&(y<-.113)&(z>=1.512)&(z<1.526))]:
        for i in np.flatnonzero(edge&site):
            here=centers[i]
            x,y,z=here
            side=1. if x>.0 else -1.
            amount=1 if draft else (29 if zone in ("temple","hair") else (49 if zone=="cheek" else 17))
            for _ in range(amount):
                if zone=="hair":
                    flow=(.173*side,.94,.726)
                elif zone=="temple":
                    up=max(-.97,min(.85,(z-1.618)/.026))
                    flow=(.16*side,1.-.63*abs(up),up)
                elif zone=="cheek":
                    flow=(.314*side,-.336,-1.)
                else:
                    flow=(side,.233,-.536)
                axis=(Vector(flow)+Vector([rng.gauss(0.,.271) for j in range(3)])).normalized()
                seed=Vector(here)+Vector([rng.gauss(0.,.00213 if zone=="cheek" else .00161) for j in range(3)])
                # 産毛の根元を地肌へばらし、髪の流れに合流させる。
                seed-=axis*(rng.uniform(.00021,.00818) if zone!="whisker" else .00112)
                start,root,j,_=tree.find_nearest(seed)
                if start is None or abs(start.z-z)>(.0095 if zone=="cheek" else .0054) or root.dot(axis)>.76:
                    continue
                tangent=axis-root*root.dot(axis)
                tangent.normalize()
                sideways=tangent.cross(root)
                size=rng.uniform(.0033,.0149) if zone=="hair" else rng.uniform(.00241,.0086)
                rise=rng.uniform(.00029,.00206)
                if zone=="cheek":
                    size*=rng.uniform(.55,1.32)
                    rise*=.811
                phase=rng.uniform(.0,2*pi)
                colour=rng.choices(range(5),weights=(.18,.28,.28,.19,.07))[0]
                if zone=="cheek" and rng.random()<.44:
                    colour=min(2,colour)
                path=[]
                for k in range(8):
                    t=k/7.
                    w=.000412*t*sin(5.1*t+phase)
                    h,n,_,_=tree.find_nearest(start+size*t*tangent+w*sideways)
                    if h is None or root.dot(n)<.319:
                        break
                    point=h+n*(rise*(.92+.24*sin(4.*t+phase))*t**.81-.000183*(1.-t)**3)
                    if path and (point-path[-1]).length>.003:
                        break
                    path.append(point)
                if len(path)==8 and (path[-1]-path[0]).length>.00181:
                    strands.append((rng.uniform(.000048 if zone=="cheek" else .000054,.000137),colour,[tuple(p) for p in path]))
    return fibres("Temples • fine roots",strands,actor.face.root,mats)


def stubble(actor,tree,mats,draft):
    """耳の前から口角までの毛流れ。密な下顎へ向かう短い房を頬の曲面に沿わせる。"""
    # 原型の左右で共通に使う頬の目印。実際の毛根は法線方向に地肌へ戻す。
    line=np.array([(77,64,1571),(73,67,1544),(73,75,1526),(68,85,1519),
                   (65,98,1512),(59,106,1507),(50,116,1510),(39,125,1522)],'f')*.001
    rng=Random(93821)
    strands=[]
    for sign in (-1.,1.):
        for _ in range(460 if draft else 4380):
            index=rng.random()*(len(line)-1)
            j=int(index)
            x,y,z=line[j]+(index-j)*(line[j+1]-line[j])
            high=rng.gauss(.00561,.00365)
            high=min(.0127,max(-.0045,high))
            weight=min(1.,max(0.,(high-.005)*117.))
            # 毛並みに微かな切れを残す。鬢から離れると毛先は喉と襟へ向かう。
            cluster=.00076*sin(y*837.)-.00052*cos(z*721.)
            seed=Vector((sign*x+rng.gauss(.0,.00131),-y+rng.gauss(.0,.00169),z+high+cluster))
            start,normal,_,distance=tree.find_nearest(seed)
            if not start or distance>.0071 or abs(start.z-seed.z)>.0039:
                continue
            flow=Vector((sign*(.243+.337*sin(y*103.)),.329*cos(x*264.)-.302,-1.))
            flow+=Vector([rng.gauss(0.,.228) for _ in range(3)])
            down=(flow-normal*normal.dot(flow)).normalized()
            across=down.cross(normal)
            rise=rng.uniform(.00061,.00216)*(1.-.219*weight)
            size=rng.uniform(.0029,.0111)*(1.-.313*weight)
            turn=rng.uniform(-.00159,.00179)
            phase=rng.random()*pi*2.
            path=[]
            for k in range(7):
                t=k/6.
                wave=.00034*t*sin(5.4*t+phase)+turn*t*t
                h,n,_,_=tree.find_nearest(start+size*t*down+wave*across)
                if not h or n.dot(normal)<.5:
                    break
                point=h+n*(rise*(.71*t+.615*sin(2.71*t))-.000194*(1.-t)**4)
                if path and (point-path[-1]).length>.00224:
                    break
                path.append(point)
            if len(path)!=7:
                continue
            shade=rng.choices(range(5),weights=(.204,.289,.257,.176,.074))[0]
            width=rng.uniform(.000097,.000206)*(1.-.19*weight)
            strands.append((width,shade,[tuple(p) for p in path]))
    return fibres("Whiskers • broken outline",strands,actor.face.root,mats)


def silvering(actor,tree,mats,draft):
    """後頭部の弧に沿い自然に襟へ落ちる白髪。外側に浮く細毛を少数混ぜる。"""
    data=actor.body.data.vertices
    coords=np.empty((len(data),3),'f')
    data.foreach_get('co',coords.ravel())
    x,y,z=coords.T
    allowed=(z>1.569)&(y>.018)&(z<1.732)
    candidates=np.flatnonzero(allowed)
    if not len(candidates):
        return
    rng=Random(6791)
    paths=[]
    for i in rng.choices(candidates,k=3379 if draft else 13362):
        seed=Vector(coords[i]) + Vector((rng.gauss(0.,.0024),rng.gauss(0.,.0024),rng.gauss(0.,.003)))
        start=tree.find_nearest(seed)[0]
        x,y,z=start
        down=Vector((-.091+sin(z*189.+x*57.)*.182+rng.gauss(0.,.084),
                1.13 if z>1.684 else .127,-.98))
        length=rng.uniform(.013,.048)
        arc=rng.uniform(.0006,.0032)
        shade=rng.choices(range(5),weights=(.164,.27,.253,.242,.071))[0]
        direction=rng.uniform(.0,2.*pi)
        thread=[]
        for step in range(9):
            k=step/8.
            p=start+length*k*down
            p.x+=.000667*sin(7.*k+direction)
            h,n,_,d=tree.find_nearest(p)
            if not h or h.z<1.533 or h.y<.012 or d>.023:
                break
            lift=arc*sin(pi*k)-.000437*(1.-k)**4+.00121*k+.000216*sin(11.*k+direction)
            thread.append(tuple(h+lift*n))
        if len(thread)==9 and (h-start).length>=.005:
            paths.append((rng.uniform(.000082,.000163),shade,thread))
    return fibres("Hair • silver whorl",paths,actor.face.root,mats)


def cloth(actor):
    """油を含んだ革と混同しないよう、毛織物と露出した肌で粗さを分ける。"""
    m=actor.body.data.materials[0]
    bs=m.node_tree.nodes.get('Principled BSDF')
    p=s.channel(m,'Attribute',attribute_name='skin_local',port=1)
    z=s.channel(m,'SeparateXYZ',p,port=2)
    y=s.channel(m,'SeparateXYZ',p,port=1)
    # 髪の隙間から見える頭皮を前額と分け、頭頂から襟に向かって地毛を残す。
    bounds=s.ramp(m,s.mathnode(m,'MULTIPLY_ADD',z,8.,-12.32),
                  [(.14,(0.,)*3),(.683,(1.,)*3)])
    scrim=s.ramp(m,s.mathnode(m,'MULTIPLY_ADD',y,6.,.42),
                  [(.329,(0.,)*3),(.837,(1.,)*3)])
    area=s.vec(m,'MULTIPLY',bounds,scrim)
    before=bs.inputs["Base Color"].links[0].from_socket
    curls=s.noise(m,s.vec(m,'MULTIPLY',p,(1.,.92,.26)),413.,4.15,.617,.476)
    dye=s.ramp(m,curls,[(.114,(.029,.027,.024)),(.59,(.103,.098,.093)),
                        (.83,(.21,.199,.174))])
    under=s.vec(m,'MULTIPLY',s.vec(m,'SUBTRACT',dye,before),area)
    s.feed(m,bs,"Base Color",s.vec(m,'ADD',before,s.vec(m,'MULTIPLY',under,(.73,)*3)))
    top=s.ramp(m,s.mathnode(m,'MULTIPLY_ADD',z,3.,-3.32),
               [(.0,(1.,)*3),(.662,(.927,)*3),(1.,(.0,)*3)])
    # 素体では左右の腕を水平に上げている。襟と標高が同じ袖にも毛織の反射を割り当てる。
    x=s.channel(m,'SeparateXYZ',p)
    sleeves=s.ramp(m,s.mathnode(m,'MULTIPLY',s.mathnode(m,'ABSOLUTE',x),3.3),
                   [(.525,(.0,)*3),(.906,(1.,)*3)])
    top=s.mathnode(m,'MAXIMUM',top,sleeves)
    warp=s.noise(m,s.vec(m,'MULTIPLY',p,(1.,.87,.173)),827.,3.3,.694,.328)
    weft=s.noise(m,s.vec(m,'MULTIPLY',p,(.183,.241,1.)),721.,2.9,.727,.25)
    grain=s.mathnode(m,'MULTIPLY_ADD',warp,.57,s.mathnode(m,'MULTIPLY',weft,.49))
    # 少し離れたときも肩の返りに残る粗い綾。下から立ち上がる毛羽をほつれの筋で分ける。
    drape=s.vec(m,'MULTIPLY',p,(.72,.91,.264))
    slubs=s.noise(m,drape,92.,3.64,.593,.412)
    twill=s.noise(m,s.vec(m,'MULTIPLY',p,(.391,.346,1.2)),238.,2.8,.574,.396)
    pile=s.mathnode(m,'MULTIPLY_ADD',slubs,.817,s.mathnode(m,'MULTIPLY_ADD',twill,.639,-.729))
    cloth=bs.inputs["Base Color"].links[0].from_socket
    wax=s.mathnode(m,'MULTIPLY_ADD',top,pile,1.)
    s.feed(m,bs,"Base Color",s.vec(m,'MULTIPLY',cloth,wax))
    s.feed(m,bs,'Sheen Weight',s.mathnode(m,'MULTIPLY',top,s.mathnode(m,'MULTIPLY_ADD',sleeves,-.157,.219)))
    s.feed(m,bs,'Sheen Roughness',.779)
    for key,value in [('Roughness',.884),('Specular IOR Level',.084),
                      ('Metallic',.006)]:
        inlet=bs.inputs[key]
        before=inlet.links[0].from_socket
        weighted=s.mathnode(m,'MULTIPLY_ADD',top,s.mathnode(m,'SUBTRACT',value,before),before)
        s.feed(m,bs,key,weighted)
    matte=bs.inputs['Normal'].links[0].from_socket
    nap=s.node(m,'Bump')
    s.feed(m,nap,'Normal',matte)
    s.feed(m,nap,'Strength',s.mathnode(m,'MULTIPLY',top,.448))
    s.feed(m,nap,'Distance',.00113)
    s.feed(m,nap,'Height',s.mathnode(m,'MULTIPLY_ADD',grain,.701,pile))
    s.feed(m,bs,'Normal',nap.outputs[0])


def wisps(actor,tree,mats,draft):
    """額の左右、頬、口元に生える短い白髪。骨格に追従する毛先の向きを分ける。"""
    data=actor.body.data.vertices
    xyz=np.empty((len(data),3),'f')
    data.foreach_get('co',xyz.ravel())
    x,y,z=xyz.T
    a=abs(x)
    paths=[]
    grey=silver_coverage(actor)
    rng=Random(4126)
    for mode,region,n in [
        ('brow',(a>.048)&(z>1.64)&(y<-.04)&(y>-.11),5216),
        ('side',(a>.067)&(z>1.572)&(z<1.658)&(y>-.071)&(y<-.011),6734),
        ('jaw',(a>.026)&(a<.072)&(y<-.074)&(z>1.481)&(z<1.533-.32*a+.019),5413),
        ('lip',(a<.036)&(y<-.122)&(z>1.507)&(z<1.518),2634)]:
        candidates=np.flatnonzero(region)
        if not len(candidates):
            continue
        for i in rng.choices(candidates,k=n//4 if draft else n):
            start=Vector(xyz[i])+Vector([rng.gauss(0.,.00184) for j in range(3)])
            start,_,index,_=tree.find_nearest(start)
            roots=mode in ('brow','side')
            coverage=float(grey[index]) if roots else 1.
            if coverage<.045:continue
            x,y,z=start
            side=-1. if x<0 else 1.
            if mode=='lip':
                axis=Vector(((.884+.5*sin(290.*x))*side,.13,-.53-.46*rng.random()))
            elif mode=='jaw':
                axis=Vector((.278*side,-.172,-1.))
            elif mode=='side':
                axis=Vector((-.087*side,.12+.91*min(1.,max(0.,(z-1.58)/.059)),-.88))
            else:
                axis=Vector((.148*side,1.,.474+.178*sin(266.*x)))
            axis+=Vector([rng.gauss(0.,.144) for j in range(3)])
            axis.normalize()
            tangent=axis.orthogonal().normalized()
            phase=rng.random()*pi*2.
            length=rng.uniform(.0041,.0173) if mode!='brow' else rng.uniform(.0083,.031)
            rise=rng.uniform(.00062,.00286)
            if roots:
                length*=.265+.728*coverage
                rise*=.417+.473*coverage
            if mode=='lip':
                rise*=rng.uniform(.81,1.46)
                length*=rng.uniform(.68,1.31)
            shade=rng.choices(range(5),weights=(.183,.261,.244,.212,.1))[0]
            path=[]
            for j in range(8):
                t=j/7.
                seed=start+length*t*axis+tangent*(.000437*sin(5.7*t+phase)*t)
                h,norm,face,dist=tree.find_nearest(seed)
                if roots and (face is None or grey[face]<.026):
                    break
                if h is None or dist>.011 or (mode=='lip' and h.z<1.501):
                    break
                offset=rise*(.21*sin(6.3*t+phase)+1.)*t**.68-.00037*(1.-t)**5
                point=h+norm*offset
                if path and (point-path[-1]).length>.005:
                    break
                path.append(point)
            if len(path)==8 and (path[-1]-path[0]).length>.0033:
                paths.append((rng.uniform(.000061,.000116)*(.36+.64*coverage),shade,[tuple(p) for p in path]))
    return fibres("Beard • individual flyaway",paths,actor.face.root,mats)
