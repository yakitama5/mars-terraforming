"""I06j。支給ガラスの実測断面を長手と短手へ張り、軸受け穴と巻き縁を閉じる。
灯具座標 u,v,h は glassmap.local と同じ左手系、全長mm。
"""
import numpy as np
from math import pi,cos,sin

N=320
LAT=80
G=3.60
BORE=12.82
TILT=np.array([.05650641,.08078282])
A,B,C=127.,101.15,102.65

def top(z,uv):
    return z+uv@TILT-4.16974
def middle(z):
    return np.stack((17.5-.144*z,11.7-.11*z),axis=-1)
def cap(az,el,d):
    """長手は丸角、短手は楕円、開口面からの高さに従って型の中心を補正。"""
    x,y,h=np.broadcast_arrays(np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el))
    r=(x**4+(y*y+h*h)**2)**(-.25)
    z=3.1+(C-d)*r*h
    # 巻き合わせた外周だけを膨らませる。根元を2階連続に接続。
    f=np.clip(1.-(z-3.1)/6.7,0.,1.)
    d=d-np.where(d==0,1.57,-.67)*(f*f*f*(10.-15.*f+6.*f*f))
    tongue=z-(z-3.1)*np.maximum(0.,1.-(z-3.1)/8.)**3
    uv=middle(tongue)+r[...,None]*np.stack(((A-d)*x,(B-d)*y),axis=-1)
    return np.concatenate([uv,top(z,uv)[...,None]],axis=-1)
def pierce(v,h,d):
    """左側の軸受け断面を v,h で指定、長手方向の負側の面との交点を解く。"""
    u=-109.
    for _ in range(9):
        z=h-TILT[0]*u-TILT[1]*v+4.16974
        center=middle(z)
        y=(v-center[...,1])/(B-d)
        w=(z-3.1)/(C-d)
        u=center[...,0]-(A-d)*(1.-(y*y+w*w)**2)**.25
    return np.stack((u,v,h),axis=-1)

class Mesh:
    def __init__(self):
        self.points=[]
        self.faces=[]
        self.fields=[]
    def add(self,pts,coat=0.,edge=0.,polish=0.):
        n=len(self.points)
        self.points.extend(pts)
        self.fields.extend(np.broadcast_to([coat,edge,polish],(len(pts),3)))
        return np.arange(n,n+len(pts))
    def link(self,a,b):
        assert len(a)==len(b)
        self.faces.extend(zip(a,np.roll(a,-1),np.roll(b,-1),b))
    def close(self,ring):
        mid=self.add([np.mean(np.array(self.points)[ring],axis=0)])[0]
        self.faces.extend((a,b,mid)for a,b in zip(ring,np.roll(ring,-1)))
    def clean(self):
        used=np.unique(np.concatenate(self.faces))
        ids=np.zeros(len(self.points),int)
        ids[used]=np.arange(len(used))
        self.faces=[tuple(map(int,ids[list(f)]))for f in self.faces]
        self.points=np.array(self.points)[used]
        self.fields=np.array(self.fields)[used]
        return self

def canopy():
    tree=Mesh()
    angle=np.arange(N)*(2*pi/N)
    # 開口から約34mmの位置に立つ耳軸。周囲は円へ数段かけて移行。
    j0,j1,i0,i1=6,27,140,161
    ix=np.r_[np.arange(i0,i1),np.full(j1-j0,i1),np.arange(i1,i0,-1),np.full(j1-j0,i0)]
    jy=np.r_[np.full(i1-i0,j0),np.arange(j0,j1),np.full(i1-i0,j1),np.arange(j1,j0,-1)]
    center=np.array([26.,27.])
    samples=cap(ix*2*pi/N,jy*pi/(2*LAT),G*.5)[:,1:]-center
    theta=np.unwrap(np.arctan2(samples[:,1],samples[:,0]))
    radial=np.stack((np.cos(theta),np.sin(theta)),1)
    borders=[]
    rims=[]
    for d in (0.,G):
        rows=[]
        for j in np.r_[np.arange(0,j0,.25),np.arange(j0,LAT)]:
            pts=cap(angle,j*pi/(2*LAT),d)
            roll=np.interp(j,[0.,1.,2.,3.,4.],[.87,.51,.15,.015,0.])
            milk=np.interp(j,[0.,1.,2.,3.],[.24,.72,.97,1.]) if d else 0.
            rows.append(tree.add(pts,milk,roll))
            if not j:continue
            if j<=j0 or j>j1:tree.link(rows[-2],rows[-1])
            else:
                a,b=rows[-2:]
                tree.faces.extend((a[k],a[k+1],b[k+1],b[k])for k in range(-1,N-1) if not i0<=k<i1)
        crown=tree.add(cap(0.,pi*.5,d)[None],float(d>0))[0]
        tree.faces.extend((a,b,crown)for a,b in zip(rows[-1],np.roll(rows[-1],-1)))
        rims.append(rows[0])
        loop=np.array(rows)[jy+3*j0,ix]
        start=np.array(tree.points)[loop,1:]
        mouth=center+radial*(BORE+.7)
        for u in np.arange(1,7)/6.:
            pts=pierce(*((1-u)*start+u*mouth).T,d)
            row=tree.add(pts,float(d>0))
            tree.link(loop,row)
            loop=row
        for a in np.linspace(0.,pi*.5,9)[1:]:
            pts=pierce(*(center+(BORE+.7*(1.-sin(a)))*radial).T,d)
            pts[:,0]+=(1. if d==0 else -1.)*.7*(1-cos(a))
            row=tree.add(pts,float(d>0)*cos(a))
            tree.link(loop,row)
            loop=row
        borders.append(loop)
    tree.link(*borders)
    outside,inside=np.array(tree.points)[rims]
    last=rims[0]
    for a in np.linspace(0.,pi,49)[1:-1]:
        uv=.5*((1+cos(a))*outside[:,:2]+(1-cos(a))*inside[:,:2])
        z=3.1-3.*sin(a)
        pts=np.column_stack((uv,top(z,uv)))
        row=tree.add(pts,.24*max(0.,-cos(a))**6,1.)
        tree.link(last,row)
        last=row
    tree.link(last,rims[1])
    return tree.clean(),theta

def smooth(table,density=4):
    a=np.asarray(table,float)
    out=[a[0]]
    for x,y,z in zip(a,a[1:],a[2:]):
        start=.265*x+.735*y
        end=.265*z+.735*y
        for t in np.linspace(0.,1.,density):
            out.append(start*(1.-t)**2+2.*y*t*(1.-t)+end*t*t)
    return np.array(out+[a[-1]])

def mount(theta):
    """衝立の内と外に沿う座金。止まりは電球の軸に直角な面。"""
    m=Mesh()
    t=np.column_stack((np.cos(theta),np.sin(theta)))
    c=np.array([26.,27.])
    axis=np.array([89.,4.,-22.])
    axis/=np.linalg.norm(axis)
    y0=np.array([4.,25.,5.])
    last=None
    def row(pts,polish):
        nonlocal last
        new=m.add(pts,polish=polish)
        if last is None:m.close(new)
        else:m.link(last,new)
        last=new
    for r,kind,offset,w in [(8.9,'back',0,.5),(10.3,'back',.44,.63),(12.,'back',1.35,.81),
            (15.,'back',1.56,.51),(18.,'back',1.81,.5),(19.7,'back',2.3,.82),
            (20.2,'back',2.86,.85),(21.,'outer',-2.71,.83),(21.25,'outer',-1.65,.56),
            (21.,'outer',-.77,.33),(20.55,'outer',-.34,.13),(19.6,'outer',-.23,.08),
            (14.,'outer',-.23,.0),(13.,'outer',-.25,.0),
            (BORE-.012,'outer',.42,.0),(BORE-.012,'inner',-.42,.0),
            (13.,'inner',.16,.04),(16.,'inner',.213,.15),(19.8,'inner',.27,.34),
            (20.6,'inner',.55,.47),(21.,'inner',.96,.79),(21.,'inner',1.65,.87),
            (20.2,'inner',2.25,.54),(18.,'inner',2.75,.16)]:
        xy=c+t*r
        if kind=='back':pts=np.column_stack((np.full(len(t),-122.50),xy))
        else:pts=pierce(*xy.T,G if kind=='inner' else 0.)
        pts[:,0]+=offset
        row(pts,w)
    # 接触面を筒の端面と同じ平面にし、中央は半径12mmの電線穴を塞がず短い凹部とする。
    u=np.cross(axis,[0.,0.,1.])
    u/=np.linalg.norm(u)
    v=np.cross(u,axis)
    if u[1]<0:u*=-1
    circle=np.outer(t[:,0],u)+np.outer(t[:,1],v)
    for z,r,g in [(-100.,17.5,.31),(-98.2,17.8,.62),(-97.45,17.37,.79),(-97.008,15.,.7),
                  (-97.008,12.3,.26),(-97.31,11.9,.12),(-99.,11.7,.0)]:
        row(y0+axis*z+r*circle,g)
    m.close(last)
    return m.clean()

def base():
    """下部は原型の水平切断半径、上部は曲げ管の直交断面を平行移動してつなぐ。"""
    m=Mesh()
    profile=[(-276.997,92.),(-276.6,93.9),(-275.1,95.2),(-273.4,95.5),(-271.1,95.28),
        (-269.9,94.5),(-268.,92.36),(-248.,89.57),(-246.,88.32),(-245.3,84.93),(-244.,84.21),
        (-241.3,83.82),(-240.,82.),(-237.,74.8),(-234.,71.2),(-231.,68.56),(-228.,65.6),
        (-225.,60.9),(-222.,57.4),(-219.,55.3),(-217.87,53.4),(-217.2,44.17),(-216.,41.1),
        (-213.,35.8),(-210.,32.2),(-207.,29.),(-204.,26.6),(-201.,24.7),(-198.,23.5),
        (-195.,24.1),(-192.,22.3),(-189.,19.8),(-186.,17.5),(-183.,17.),(-180.,17.8),(-177.,19.3),
        (-174.1,19.4),(-171.,23.4),(-168.,26.),(-165.,27.6),(-162.,28.6),(-159.,29.),
        (-156.,28.),(-153.,26.3),(-150.,23.8),(-147.,20.5),(-144.,18.1),(-141.,17.6),
        (-138.,15.),(-135.,14.5),(-132.,15.2),(-129.,16.5),(-126.,17.6),(-123.,19.5),
        (-120.,19.8),(-117.,18.1),(-114.,14.1),(-111.,12.6),(-108.,10.3)]
    theta=np.arange(144)*2*pi/144
    last=None
    for h,r in smooth(profile):
        x,y=-50.18-.017*(h+277.),-11.-.026*(h+277.)
        pts=np.column_stack((x+r*np.cos(theta),y+r*np.sin(theta),np.full(len(theta),h)))
        row=m.add(pts,polish=.24)
        if last is None:m.close(row)
        else:m.link(last,row)
        last=row
    path=np.array([[x,y,h],[-53.31,-15.51,-102],[-55.5,-24.,-88.5],[-60.,-37.,-79.],
         [-67.,-65.,-55.],[-74.,-94.,-33.],[-78.,-107.,-19.],[-83.,-110.,-3.],
         [-105.,-107.,15.],[-125.,-97.,26.],[-141.,-74.,28.],[-144.,-30.,27.],
         [-144.,5.,27.],[-143.,16.,27.],[-134.,26.,27.],[-122.505,26.,27.],[-111.010,26.,27.]])
    # 区分3次 Bスプライン。曲率変化で管が捻じれないよう法線の変化だけを運ぶ。
    seg=[]
    for a,b,c,d in zip(path,path[1:],path[2:],path[3:]):
        for t in np.linspace(0.,1.,9,endpoint=False):
            seg.append(((1-t)**3*a+(3*t**3-6*t*t+4)*b+(-3*t**3+3*t*t+3*t+1)*c+t**3*d)/6.)
    seg=np.array([path[0],*seg,path[-2]])
    axis=np.gradient(seg,axis=0)
    axis[1]=.5*(path[2]-path[0])
    axis[-1]=[1.,0.,0.]
    axis/=np.linalg.norm(axis,axis=1,keepdims=True)
    u=np.array([1.,0.,0.])
    for i in range(1,len(seg)):
        u-=axis[i]*(axis[i]@u)
        u/=np.linalg.norm(u)
        v=np.cross(axis[i],u)
        r=np.interp(i,[1,11,44,74,85,91,103,109,114,121,len(seg)-1],[9.93,8.9,9.1,9.,8.4,10.3,8.3,7.84,8.31,8.72,8.9])
        row=m.add(seg[i]+r*(np.outer(np.cos(theta),u)+np.outer(np.sin(theta),v)),polish=.18)
        m.link(last,row)
        last=row
    m.close(last)
    return m.clean()

def ceiling(uv):
    """内壁の陰関数を引き鎖の鉛直線で解く。"""
    z=103.
    for _ in range(12):
        a=(uv-middle(z))/[A-G,B-G]
        z=3.1+(C-G)*np.sqrt(np.sqrt(1.-a[...,0]**4)-a[...,1]**2)
    return top(z,uv)

def pull():
    """支給品の球間隔と玉飾りに合わせ、下端から内壁の台座まで閉じた一本にする。"""
    m=Mesh()
    theta=np.arange(48)*2*pi/48
    unit=np.stack((np.cos(theta),np.sin(theta)),1)
    center=np.array([67.44,5.16])
    peak=ceiling(center)-.12
    profile=[(-169.38,1.5),(-168.92,3.77),(-167.42,5.6),(-165.,6.87),(-162.,7.11),
             (-159.,7.15),(-156.,6.75),(-153.85,5.4),(-152.,2.4),(-151.56,1.05)]
    n=round((peak-17.+151.56)/5.72)
    step=(peak-17.+151.56)/n
    for i in range(n):
        start=-151.56+i*step
        profile.extend((start+f*step,r)for f,r in ((.12,1.07),(.23,1.64),(.39,2.13),(.52,2.2),(.64,2.13),(.8,1.65),(.91,1.06)))
    profile+=[(peak-17.,1.02),(peak-16.85,3.15),(peak-16.4,3.65),(peak-15.3,3.65),
        (peak-14.9,3.34),(peak-13.5,3.72),(peak-12.,5.58),(peak-10.3,6.26),
        (peak-6.3,6.26),(peak-5.9,5.83),(peak-5.4,6.28),(peak-4.4,6.36),
        (peak-3.7,6.86),(peak-3.,7.97),(peak-2.4,8.34),(peak-1.7,8.34),
        (peak-1.1,7.87),(peak-.6,7.21),(peak,6.5)]
    last=None
    for z,r in profile:
        uv=center+r*unit
        t=np.clip(1.-(peak-z)/15.,0.,1.)
        h=z+t*(ceiling(uv)-peak-.016)
        row=m.add(np.column_stack((uv,h)),polish=.3)
        if last is None:m.close(row)
        else:m.link(last,row)
        last=row
    for r in np.arange(5.75,.3,-.75):
        uv=center+r*unit
        row=m.add(np.column_stack((uv,ceiling(uv)-.016)))
        m.link(last,row)
        last=row
    m.close(last)
    return m.clean()
