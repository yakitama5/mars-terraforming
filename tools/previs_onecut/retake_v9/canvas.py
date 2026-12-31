"""01。引き始めた月から張った索をたどり、風を受ける帆の裏へ潜る。"""
import math
import numpy as np
from mathutils import Vector

import stage as s
import craft as c
import rigging as rig
from clock9 import smooth, ease, OLD, load


def fittings(sc, x, v, loft, tie):
    # 帆桁と平行な座標で麻布をくり抜き、目の周囲は厚い帆布を二重に縫い止める。
    base = loft(x,v)
    rng = np.random.default_rng(1470)
    keep = np.ones((len(v)-1, x.shape[1]-1), bool)
    packing = rig.hemp(2.68)
    eyelets = []
    for at in np.arange(-3.4,4.64,.245):
        h = at+rng.uniform(-.036,.033)
        edge = -1.255-.668*h
        d = rng.uniform(.06,.089)
        px,_,pz = loft(np.asarray(h-.043),np.asarray(d)).tolist()
        iu = np.where(np.abs(x[0]-h)<.29)[0]
        jv = np.where(v[:,0]<.493)[0]
        ii = np.s_[0:jv[-1]+1,iu[0]:iu[-1]+1]
        xx,yy,zz = base[ii].transpose(2,0,1)
        dx,dz = xx-px, zz-pz
        radius = np.hypot(dx,dz)
        angle = np.arctan2(dz,dx)
        spread = rng.uniform(8.7,12.1)
        wave = np.sin(spread*np.sin(angle+.84)+angle*2.+.318*np.sin(radius*44.))
        pull=.046+.018*np.sin(31.71*h+1.62)
        yy += pull*wave*np.exp(-radius*6.14)*np.clip(-13.*dz+.24,.0,1.)
        yy -= .025*np.exp(-np.square((dx+.16*dz+.43*h*dz)/.028)-np.square(dz/.208))*np.clip(-dz*13.,0.,1.)
        yy *= np.clip((radius-.032)/.047,0.,1.)
        # かがり糸は個別の針穴を通す。索の通る穴だけを縦長に開け、金具は使わない。
        tangent=.832*dx-.555*dz
        upright=.555*dx+.832*dz
        axial=np.hypot(tangent,1.54*upright)
        rr=(axial[:-1,:-1]+axial[1:,1:])*.5
        keep[:len(jv)-1,iu[0]:iu[-1]] &= rr>.0131
        for j in range(23):
            t=math.tau*(j+rng.uniform(-.26,.26))/23.
            si,co=math.sin(t),math.cos(t)
            fray=rng.uniform(.015,.026)
            path=[(px+r*(.832*co+.36*si),yp,pz+r*(-.555*co+.55*si))
                  for r,yp in ((fray,.0031),(.0112,.0039),(.0101,-.0038),
                              (.0147,-.0052),(fray,-.0021),(fray,.001))]
            c.thread("Buttonhole",path,rng.uniform(.00094,.00167),packing,resolution=1)
        eyelets.append((h,edge,px,pz))
    # 頭綱の括りに沿って布を引き上げ、その中間を帆の腹側へ落とす。
    # 針穴の周りは元の位置を守り、結びの間だけ荷重を受ける。
    anchor=np.array([e[0]-.043 for e in eyelets])
    span=np.interp(x[0],anchor,np.arange(len(anchor)))
    weight=.014+.0071*np.sin(span*3.79+.47)
    sag=weight*np.sin(math.pi*span)**2
    base[:,:,2]-=sag[None,:]*np.exp(-v*7.)*np.clip((.075-v)*31.,0.,1.)
    sail = s.grid("Course • raised canvas",base,rig.canvas(True))
    rig.bind_uv(sail,x,v)
    # 先に UV を全頂点に保持する。形状キーの頂点順を変えず、穴部分の面だけ除く。
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(sail.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.faces[int(i)] for i in np.flatnonzero(~keep.ravel())],context='FACES_ONLY')
    bm.to_mesh(sail.data)
    bm.free()
    # 帆桁の斜めの座標で、元綱をまたいで麻の細索を二重に括る。
    for h,edge,px,pz in eyelets:
        tilt=rng.uniform(-.058,.059)
        windings=2 if rng.random()<.71 else 3
        bends=[]
        for j in range(windings):
            a=np.linspace(0.,math.tau,127)[:-1]
            across=(j-(windings-1)/2.)*.0073
            b=.097+rng.uniform(-.002,.0061)+.004*j
            height=(1.-np.cos(a))*.5
            dx,dy,dz=h-px,.047,edge+.054-pz
            t=height*(1.+.065/((dx*dx+dz*dz)**.5))
            lean = .45*across+.013*np.sin(a*2.+j*3.5)
            cross=tilt*height+across+lean*height
            y=-b*np.sin(a)+dy*t
            u=px+t*dx+.832*cross
            z=pz+t*dz-.555*cross
            line=np.column_stack((u,y,z))
            bends.append(line)
            rig.yarn("Hitch",line,.0057,tie,33+j,True)
        # 短い巻留めと、結び目から出る切り端。帆布の上から風下へ折り返す。
        i=rng.integers(12,17)
        p=np.mean(np.asarray(bends)[:,i,:],axis=0)
        axis=bends[0][i+1]-bends[0][i-1]
        axis/=np.linalg.norm(axis)
        cross=np.cross(axis,(0.,1.,0.))
        cross/=np.linalg.norm(cross)
        out=np.cross(cross,axis)
        angle=np.linspace(-.93,rng.uniform(14.7,20.2),136)[:,None]
        reach=.0096+.0031*(windings-2)+.0011*np.sin(angle*2.)
        coil=p+axis*(.00112*angle-.011)+reach*(cross*np.cos(angle)+out*np.sin(angle))
        rig.yarn("Seizing",coil,.00393,packing,i)
        start=coil[0]
        handed=1 if rng.random()<.48 else -1
        t=np.linspace(0.,1.,28)[:,None]
        tail=start+np.array((handed*rng.uniform(.011,.027),.022,-rng.uniform(.021,.049)))*t
        tail+=np.column_stack((.006*np.sin(t*3.2),-.012*np.sin(t*2.),.0046*np.sin(t*5.9)))
        rig.yarn("End",tail,.0043,packing,i)
    return sail


def cloth(sc):
    tie = rig.hemp(1.83)
    def loft(x,v):
        edge = -1.255-.668*x
        lift = np.sin(1.27*x+.27*v)
        p = 2.*np.pi*x/.486
        join = np.exp(-((np.sin(p*.5))/.149)**2)
        folds = (.031*np.sin(p*.44+.49*v+lift)+.004*np.sin(p*1.7-1.2*v+.94*lift)
                 +.0021*np.cos(58*x+1.9*v+.49*np.cos(p+2*v))+.0032*join)
        pleat=p*.824+1.04*np.sin(4.11*x+1.17*v)+.43*np.sin(v*1.87)+.53*lift
        valley=np.sin(pleat*.5+.31*np.sin(p*.27))
        folds += .057*np.sin(pleat)+.031*np.exp(-(valley/.366)**2)
        folds += .013*np.sin(2.32*pleat+.69*np.sin(2.37*v))
        # 布を折り込んだ幅30 mmの重ね代。片側の折山に二枚分の厚さをつける。
        hemline=(x+.243)%.486-.243
        lap=.5*(np.tanh((hemline+.0165)/.00165)-np.tanh((hemline-.0165)/.00132))
        piping=.00221*np.exp(-np.square((hemline-.0156)/.0027))
        folds-=.00339*lap+piping
        swell = -.17*np.sin(.78*v)-.08*np.sin(.62*v+.88*x)
        put = 1.-np.exp(-v*4.)
        hem = .014*np.exp(-((v-.054)/.009)**2)-.009*np.exp(-((v-.06)/.006)**2)
        # 帆桁の括りでできる斜めのひだと、風の腹を横切る引きつれ。
        # 張りを受ける折り目は括りの根から放射し、風の側に伸びる。
        ray = np.sin(math.pi*(x+3.4+.11*v+.046*v*lift)/.245)
        gather = np.exp(-(ray/(.19+.072*v))**2)
        hollow = np.exp(-((ray-.43)/(.27+.047*v))**2)
        creases = (.039*gather-.021*hollow)*np.exp(-v*1.342)
        creases += .0058*np.sin(25.*x+13.*v+4.*np.sin(4.*x+v))
        creases += .012*np.sin(16.*v+6.*x+.96*np.sin(9.*x+lift)-2.6*np.cos(4.*v+x))
        creases += .022*np.sin(7.6*v+3.15*x+2.4*np.sin(x*3.1+1.27*v))
        creases -= .011*np.exp(-((v-1.134)/.081)**2)
        creases += .007*np.sin(2*p+.85*np.sin(v*4.)+3.*v)*np.exp(-v*.97)
        waver = np.cos(4.83*x-.69*v+1.3*np.sin(21.36*x+v*4.49))
        sag = (v+.9*x+.037*waver+.024*np.sin(13.2*v+6.3*x))
        creases += .0037*np.sin(31.*sag+3.*np.cos(x*7.2-v*1.27))*np.exp(-.419*v)
        creases += .0021*np.cos(64.*sag+1.19*waver)*(.47+.47*np.sin(8.3*v-3.7*x))
        return np.stack((x+.086*v+.026*v*lift+.021*put*np.sin(6.6*v+.8*x),put*(folds+swell+creases)+hem,edge-v),axis=-1)

    repeats=np.arange(-7,10)*.486
    lip=np.array([-.023,-.019,-.0175,-.016,-.0145,-.013,.011,.013,.0148,.016,.0173,.019,.022])
    span=np.r_[np.linspace(-3.5,4.69,1397),(repeats[:,None]+lip[None,:]).ravel()]
    span=np.sort(span)
    x,v = np.meshgrid(span[np.r_[True,np.diff(span)>.00028]],np.linspace(.0,4.8,349)**1.19)
    sail = fittings(sc,x,v,loft,tie)
    mask = (1.-np.exp(-v*4.6))*np.clip((v-.107)/.169,.0,1.)
    def bend(dy,dz):
        return np.stack((-.071*mask*dy,mask*dy,mask*dz),axis=-1)
    rig.deformation(sail,"Gust",bend(-.176*np.sin(.78*v),.093*np.sin(.6*v)),
                    lambda t: .52+.41*math.sin((t-40.)*.077),sc.frame_end)
    phase = 4.6*v+9.6*x+np.sin(8.*x)+.36*np.cos(6.23*v)
    for i,a in enumerate((0.,math.pi/2)):
        delta = bend(.017*np.sin(phase+a),.008*np.cos(phase+a))
        rig.deformation(sail,"Ripple",delta,lambda t: math.cos(.193*t+a),sc.frame_end)
    # 太い縁綱を縫い込んだ帆の頭と、桁に回した短い括り。
    x = np.linspace(-3.5,4.69,780)
    a,b = loft(x,0.*x)[[0,-1]]
    rig.cable("Bolt rope",a,b,.025,tie)
    c.rod("Yard",a+Vector((0.,.047,.054)),b+Vector((0.,.047,.054)),
          .061,c.spar(),end=.052,sides=48)
    return sail


def path(t):
    x = 1.541-.09*smooth(0.,28.,t)-.013*t-1.54*ease(-10.,80.,t)+.27*ease(47.,87.,t)
    z = -2.86*ease(0.,104.,t)+.015*math.sin(t*.091)
    d = 3.38-2.27*ease(12.,105.,t)
    return x,z,d


def build(sc,draft,cut):
    # 速い索と織り目が溶け合わないよう、このカットは露光を短くする。
    sc.render.motion_blur_shutter = .213
    cloth(sc)
    cordage = s.obj("Shroud • stretch")
    rig.cable("Stay",(-1.82,-.706,3.41),(1.824,-.706,-3.42),.039,
                        rig.hemp(1.48),cordage,True)
    s.world((.153,.235,.377), .132)
    sun = s.light("Moon behind linen",'AREA',(.431,.642,.975),29.,(.016,1.048,-.968),
                  (0.,0.,-1.1),(.63,.69))
    s.light("Sea • trough",'AREA',(.291,.443,.682),3.7,(.8,-1.46,-2.6),(-.34,0.,-.56),(1.5,.28))
    s.light("Cloud slit",'AREA',(.53,.78,1.),17.7,(2.2,.52,.42),(.1,-.55,-.32),(.43,1.97))
    s.light("Yard • salt spray",'AREA',(.532,.661,.89),1.858,(1.83,-.564,-1.056),
            (.26,.0,-1.36),(.863,.335))
    s.light("Leech • skimming light",'AREA',(.563,.7,.912),4.29,
            (-1.93,-.514,-.913),(.26,-.14,-1.581),(.28,1.78))
    s.light("Stay • skylight",'AREA',(.496,.666,1.),11.3,(.71,-1.19,.46),(.14,-.70,.03),(.18,1.09))
    # 海面の反射が下から帆に返り、うねりの明部へつながる。
    reflected=s.light("Moving water",'AREA',(.448,.673,1.),.0,(0.,-.44,-3.),
                      (.01,0.,-3.),(1.82,.169))
    s.light("Halyard • silver edge",'AREA',(.481,.655,1.),2.76,(-.63,-1.22,.15),
            (-.18,-.71,.01),(.187,.79))
    scattered=s.light("Moon • cloth bloom",'SPOT',(.744,.883,1.),.0,(.016,1.72,-.968),
                      (0.,0.,-1.1))
    scattered.data.spot_blend=.831
    scattered.data.shadow_soft_size=.091
    def disk_at(t):
        x,y,r = load(OLD/f"landscape/shore/{1231+t}.json")["disk"]
        return [x+.074+.012*t+178.*ease(9.,87.,t),y-.045-.011*t-216.*ease(9.,87.,t)+118.*smooth(19.,69.,t),r+.039]
    sc.camera.data.dof.use_dof = True
    for f in range(0,sc.frame_end+2):
        t = f-1.
        x,z,d = path(t)
        s.place(sc.camera,(x,-d,z),(x,.0,z))
        sc.camera.data.lens = 44.
        sc.camera.data.dof.focus_distance = d-.70+.524*smooth(36.,58.,t)-.123*smooth(59.,78.,t)
        sc.camera.data.dof.aperture_fstop = 5.6+12.5*smooth(31.,70.,t)
        sc.render.motion_blur_shutter=.213-.082*smooth(45.,53.,t)-.071*smooth(55.,81.,t)
        s.key(sc.render,f,'motion_blur_shutter')
        s.camera_key(sc.camera,f)
        cordage.location.x = .046*math.sin(.099*t)+.007*math.sin(.37*t)
        cordage.rotation_euler.y = .036*math.sin(.053*t)
        k=smooth(68.,95.,t)
        target=Vector((x-.24*(1.-k),0.,z-.81+1.36*k))
        reflected.location=target+Vector((.087*math.cos(t*.21),-.57,-.363))
        s.look(reflected,target)
        reflected.data.energy=(2.54+.72*math.sin(.32*t))*smooth(62.,90.,t)
        s.key(reflected,f,'location','rotation_quaternion')
        s.key(reflected.data,f,'energy')
        # 透ける拡散光の中心は、今隠れつつある円盤の視線と帆が交わる位置。
        px,py,r = disk_at(int(t))
        k=d/(44.*1280./36.)
        hit=Vector((x+k*(px-640.),0.,z+k*(360.-py)))
        ray=(hit-sc.camera.location).normalized()
        scattered.location=hit+ray*1.69
        s.look(scattered,hit)
        scattered.data.spot_size=2.*math.atan(1.49*r*k/1.76)
        scattered.data.energy=232.*smooth(29.,49.,t)*smooth(81.,63.,t)
        s.key(scattered.data,f,"spot_size")
        s.key(scattered,f,"location","rotation_quaternion")
        s.key(scattered.data,f,"energy")
        sun.data.energy = (27.-12.7*smooth(37.,55.,t)*smooth(84.,64.,t))*(1.+.125*math.sin(t*.136))
        s.key(sun.data,f,'energy')
        s.key(cordage,f,'location','rotation_euler')
    def card(sc,f):
        t = f-1
        ref = 1231+t
        disk = disk_at(t)
        start,end = [s.follow(sc,cordage.matrix_world@Vector(p)) for p in
                     [(-1.82,-.706,3.41),(1.824,-.706,-3.42)]]
        return dict(rope=[start,end],reference=ref+22.*smooth(11.,62.,t),disk=disk,eye=path(t))
    return lambda f: None,card
