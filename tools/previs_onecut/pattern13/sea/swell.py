"""旧カラックの吃水、航跡と外洋スペクトルを両舷まで延長する。"""
import math

import bpy
import numpy as np

import ocean
import stage as s
import tide
from rigging import deformation
from sea import escort


def modes():
    for wave, factor in zip(tide.modes(), (1.61,1.82,1.79,1.76,1.94,1.64,1.9,2.16,1.4)):
        k,h,w,a,phase = wave
        yield k,h,w,a*factor,phase


def level(x,y,t,large=False):
    return sum(a*np.sin(k*x+h*y+w*t+p) for k,h,w,a,p in modes() if not large or a>.17)


def body(t):
    aft,mid,bow = [float(level(x,0.,t-.26,True)) for x in (-9.,0.,9.)]
    height = .32*aft+.36*mid+.32*bow-.32
    heel = .052*math.sin(2.1*t+.3)+.023*math.sin(3.1*t)-.033
    trim = math.atan2(.71*(aft-bow),18.)+.004*math.sin(3.*t)-.011
    return height,heel,trim


def surface(sc):
    mat = ocean.surface(sc, True)
    foam = next(n for n in mat.node_tree.nodes if n.type=="ATTRIBUTE" and n.attribute_name=="Foam")
    links = [link.to_socket for link in foam.outputs["Fac"].links]
    p = s.node(mat,"TexCoord").outputs["Object"]
    z = s.channel(mat,"SeparateXYZ",p,port=2)
    def mad(x,a,b):
        return s.mathnode(mat,"MULTIPLY_ADD",x,a,b)
    # 飛沫が砕けるのは頂上の数十cm。緩い谷には泡を残さない。
    advected = next(n for n in mat.node_tree.nodes if n.type=="VECT_MATH" and n.operation=='ADD')
    plume = s.noise(mat,s.vec(mat,"MULTIPLY",advected.outputs[0],(.46,1.05,1.41)),1.86,4.4,.61,.64)
    cap = mad(z,1.29,mad(plume,1.51,-1.64))
    cap = s.mathnode(mat,"MAXIMUM",0.,cap)
    combined = s.mathnode(mat,"MINIMUM",1.,mad(foam.outputs["Fac"],1.46,cap))
    for dst in links:
        mat.node_tree.links.new(combined,dst)
    # 風で砕けた細いしわを法線に重ね、反射は波頭に沿う短い筋へ分ける。
    bs = next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    f = advected.outputs[0]
    small = s.noise(mat,s.vec(mat,"MULTIPLY",f,(2.15,8.46,1.86)),.87,3.12,.56,.31)
    bump = s.node(mat,"Bump")
    s.feed(mat,bump,"Normal",bs.inputs["Normal"].links[0].from_socket)
    s.feed(mat,bump,"Height",small)
    s.feed(mat,bump,"Distance",.0163)
    s.feed(mat,bump,"Strength",.619)
    s.feed(mat,bs,"Normal",bump.outputs[0])
    s.feed(mat,bs,"Coat Normal",bump.outputs[0])
    for field in ("Roughness","Coat Roughness"):
        socket=bs.inputs[field].links[0].from_socket
        # 泡は空を拡散させる。水だけの面には短い風波の稜線を残す。
        s.feed(mat,bs,field,s.mathnode(mat,"MULTIPLY",socket,mad(combined,.109,.851)))
    return mat


def mesh(sc,draft,frame):
    def axis(a,b,count,regions):
        ramp = np.linspace(0.,1.,121,dtype="f")[1:]
        run = ramp*120.*(b-a)/count + 1450.*ramp**4
        nodes = np.r_[(a-run)[::-1],np.linspace(a,b,count),b+run].astype("f")
        # 手前の反射の帯と船首だけ二分する。境界は同じ頂点を共有する。
        active = np.zeros(len(nodes)-1,dtype=bool)
        for low,high in regions:
            active |= (nodes[:-1]>=low)&(nodes[:-1]<high)
        at = np.r_[0,np.cumsum(active.astype('i')+1)]
        return np.interp(np.arange(at[-1]+1),at,nodes).astype("f")
    n = 428 if draft else 754
    x,y = np.meshgrid(axis(-40.,27.,n,[(-30.,-12.),(6.2,12.6)]),
                      axis(-16.,45.,n,[(-1.,6.2),(15.,31.7)]))
    height,foam = tide.track(x,y)
    fringe = np.clip((-x-4.)*.105,0.,1.)
    foam *= 1.-.094*fringe
    lift,fleece = escort.wash(x,y,frame)
    height += lift
    foam += fleece
    trail = np.maximum(0.,-x-12.)
    v = np.abs(y)
    wavering = .28*np.sin(3.7*trail+.36*v)+.24*np.cos(1.6*v+trail*.93)
    eddy = np.exp(-np.square((v-1.86-.306*trail+wavering)/.67)-trail*.064)
    foam += .82*eddy*np.minimum(1.,trail*.67)*(.75+.25*np.cos(1.59*x+3.42*y))
    foam += .347*np.exp(-np.square((v-4.45)/.74)-np.square((x-.4)/10.6))
    # 舵の両側から流れた泡が螺旋をほどいて、白波の内側で合流する。
    lace = (.061*trail+.47)*np.sin(.965*trail+1.64*y)
    wash = np.exp(-np.square((y-lace)/(.89+.21*trail))-.073*trail)
    wash *= np.minimum(1.,trail*.49)*(.71+.22*np.sin(4.98*y+1.13*x)+.21*np.cos(3.5*x-1.4*y))
    foam += .671*wash
    height += .42*eddy*np.minimum(1.,trail*.66)+.16*wash
    # 船首から左右に開く砕波。二筋のうねりの間に泡が集まる。
    stem = np.maximum(11.83-x,.0)
    ridge = v-tide.half_beam(x)-.415-.073*stem-.112*np.sin(x*3.61)
    lobe = np.exp(-np.square((x-9.08)/3.88))*np.clip(12.03-x,0.,1.)
    lip = np.exp(-np.square(ridge/.48))
    fall = np.exp(-np.square((ridge-.513)/.812))
    line = np.exp(-np.square((ridge-.977+.19*np.sin(3.21*x))/.243))
    chop = .063*np.sin(6.66*x+2.75*v)+.058*np.sin(4.01*x-5.72*v)
    height += lobe*((.477+chop)*lip+(.327+chop)*fall+.119*line)
    foam += lobe*(.65*fall+.601*line+.428*lip)
    broken = np.exp(-np.square((ridge-1.37+.237*np.sin(1.9*x))/1.04))
    foam += .486*lobe*broken*(1.+.53*np.sin(6.62*x-2.87*v))
    shape = np.stack((x,y,height),-1)
    sea = s.grid("Swell • ship frame",shape,surface(sc))
    attr = sea.data.attributes.new("Foam",'FLOAT','POINT')
    attr.data.foreach_set('value',np.ascontiguousarray(foam,"f").ravel())
    for i,(k,h,w,a,phase) in enumerate(modes()):
        for q in (0,1):
            # 重力波に水平変位を加える。泡の密度も同じ波頭の座標から求める。
            az = k*x+h*y+phase+q*math.pi*.5
            orbit = .37*a*np.cos(az)/math.hypot(k,h)
            delta = np.stack((-k*orbit,-h*orbit,a*np.sin(az)),-1)
            deformation(sea,f"Swell {i:02}",delta,
                        lambda n: math.cos(w*tide.time(n+1)-q*math.pi*.5),sc.frame_end)
    # 前景の風波に面を与える。外洋の座標と船の航走距離の差で位相が移る。
    foreground = np.exp(-np.square((x+21.)/10.7)-np.square((y-24.)/8.4))
    envelope = np.maximum(foreground,lobe*fall)
    for length,amp,deg,p in ((.461,.0101,-109.,.11),(.332,.00656,-73.,2.46),
                            (.249,.00425,61.,1.832)):
        k = math.tau/length
        u,d = math.cos(math.radians(deg)),math.sin(math.radians(deg))
        phase = k*(u*x+d*y)+p+.852*np.sin(4.11*x-3.22*y+p)+.59*np.cos(8.2*y+2.6*x-p)
        w = k*u*tide.SPEED-math.sqrt(9.81*k+.000073*k**3)
        band = amp*envelope*(1.+.32*np.sin(5.117*x+3.16*y+p))
        for q in (0,1):
            theta = phase+q*math.pi*.5
            shift = .411*band*np.cos(theta)
            delta = np.stack((-u*shift,-d*shift,band*np.sin(theta)),-1)
            deformation(sea,"Wind • short crest",delta,
                        lambda n: math.cos(w*tide.time(n+1)-q*math.pi*.5),sc.frame_end)
    # 船首が大きなうねりに刺さる位置で泡の稜線を一段持ち上げる。
    pulse = lobe*(lip+.386*fall)
    delta=np.stack((-.043*pulse,.163*np.sign(y)*pulse,.221*pulse),-1)
    deformation(sea,"Bow • pressure",delta,lambda n: math.sin(tide.time(n+1)*3.27+.48),sc.frame_end)
    return sea


def spray():
    # 旧版の飛沫の放物線の起点を、今回の大きなうねりの瞬間高さに合わせる。
    update = ocean.spray()
    spray = bpy.data.objects["Spray • drops"]
    spray.scale.y = -1.
    mesh = spray.data
    bs = next(n for n in mesh.materials[0].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Emission Strength'].default_value = .149
    xyz = np.empty((len(mesh.vertices),3),"f")
    rng = np.random.default_rng(718)
    n = len(xyz)//5
    size = .29+.94*rng.random(n)**1.6
    dx_seed,dy_seed,dz_seed = rng.normal(size=(3,n)).clip(-2.12,2.12)
    def frame(f):
        update(f)
        t = tide.time(f)
        mesh.vertices.foreach_get("co",xyz.ravel())
        dx = xyz.reshape(-1,5,3)
        center = dx.mean(axis=1,keepdims=True)
        x,y,z = center[:,0,:].T
        dz = level(x,-y,t) - tide.level(x,y,t)
        jet = np.exp(-np.square((x-9.31)/3.93))
        # 船首と水面が出会う位相で飛沫が上がり、大きなうねりへ戻る。
        strike = 1.18+.685*math.sin(t*3.27+.48)+.21*math.sin(t*6.41)
        aft = np.exp(-np.square((x+13.)/3.2))
        dx += (dx-center)*(.524+(size*(1.32*jet+.344*aft))[:,None,None])
        # 水面の盛上がり自体には上向きの加速を足さない。
        pressure,_ = tide.track(x,y)
        rise = np.clip(z-tide.level(x,y,t)-pressure,.0,2.)
        # 舷側へ当たった水塊を外へ押し広げ、飛沫の先端を風下へ倒す。
        fan = (jet*(.38+.854*strike)+.51*aft)*rise
        dx[:,:,0] += ((-.66+.651*dx_seed)*fan)[:,None]
        dx[:,:,1] += (np.sign(y)*(.85+.43*dy_seed)*fan)[:,None]
        dz += (.636+.35*dz_seed)*jet*strike*rise+.224*jet+.197*aft*rise
        xyz[:,2] += np.repeat(dz,5)
        mesh.vertices.foreach_set("co",xyz.ravel())
        mesh.update()
    return frame
