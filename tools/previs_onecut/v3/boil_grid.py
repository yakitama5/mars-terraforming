"""発射台の噴流と巻き込まれる流体。密度・混合層・空気の割合を独立した3D格子へ。"""
import hashlib
import json
from pathlib import Path
import numpy as np
from weather_grid import Turbulence,ease,ROOT

TILES=('turnover','steam','carbon','shreds','jet','vent')


def directory():
    tag=hashlib.sha256(Path(__file__).read_bytes()+
            Path(__file__).with_name('weather_grid.py').read_bytes()).hexdigest()[:16]
    return ROOT/('plume_'+tag)


def curl(kind,x,y,z):
    noise=Turbulence(491+23*kind)
    # 流れの芯の周りに直径の違う渦輪を重ね、細かな周縁は移流後の座標で作る。
    h=noise(x*1.96,y*1.83,z*2.31)
    g=noise(y*2.63,z*2.21,x*2.01+8)
    j=noise(y*5.04,x*4.52,z*5.36-7)
    r=np.hypot(x+.11*h,y+.146*g)
    a=1.56*np.exp(-4.5*((r-.45)**2+(z+.19*g)**2))+.18*j
    u=(r-.46)*np.cos(a)-z*np.sin(a)+.46
    v=(r-.46)*np.sin(a)+z*np.cos(a)
    scale=(r+.61*(u-r))/(r+.01)
    x=x*scale+.18*h+.063*j
    y=y*scale+.16*g+.055*j
    z=.34*z+.66*v+.12*h-.1*g
    base=noise(x*2.45,y*2.21,z*2.35)
    lump=noise(4.23*x+g,4.21*y,4.34*z+h)
    billow=noise(7.63*x+lump,7.5*y+h,8.6*z+g)
    roll=noise(14.1*x+h,13.63*y+base,15.71*z+lump)
    edge=noise(x*27.6+billow,27.5*y+roll,25.6*z+base)
    loose=noise(x*54.,y*55.+roll,z*41.+edge)
    turb=.34*base+.23*lump+.16*billow+.104*roll+.062*edge+.029*loose
    return turb,g,h,j,edge


def boil(kind,x,y,z):
    noise,g,h,j,edge=curl(kind,x,y,z)
    r=np.sqrt(x*x+y*y+z*z)
    # 比重の大きい核、転覆する小さい塊、外側の筋。球の一枚殻を作らない。
    core=np.sqrt((x+.088*g)**2+(y+.094*h)**2+(z+.06*j)**2)
    value=.656-core+noise*.67+.113*g-.062*j
    if kind==3:
        value=value-.14-.13*np.sin(8.*(z+.234*h)+4.*x)-.054*edge
    density=(.075*ease(4.3*(value+.19))+.62*ease(7.2*(value+.042))+.305*ease(5.*(value-.1)))
    density*=ease((.994-r)*7.1)
    den=density*np.clip(.84+.76*noise+.16*j,.21,1.16)
    # 外気を巻きこんだ縁にだけ炎が残る。
    heat=density*ease(4.31*(noise-.11+.223*j-.15*g+.126*edge))*ease(5.1*(.5-value))
    return den,heat


def jet(x,y,z):
    # 格子の上端の手前がベルの口。下流で広がる混合層と軸方向の筋を別の解像度で保持。
    noise=Turbulence(9588)
    s=.5-.5*z
    a=noise(9.8*x,9.8*y,8.28*s)
    b=noise(18.*x+a,18.*y,15.4*s)
    c=noise(41.*x+b,41.*y,32.*s+a)
    d=noise(6.1*x,6.1*y,4.9*s)
    fringe=noise(10.4*x+a,10.4*y+b,13.4*s)
    mix=.47*a+.285*b+.142*c+.16*fringe
    # 口縁内側から飛び出す短い芯。遠い下流では透明なガスと細い炎に分かれる。
    shock=.042*np.cos(s*28.-s*s*14.)
    narrow=.53+.11*np.exp(-6.1*s)+shock-.24*s
    rad=np.sqrt(x*x+y*y)
    radius=rad-(.068+.36*s)*mix-.086*d
    cone=ease(17.2*s)*ease(6.81*(1.-s))
    axial=1.-ease((s-.09)*1.17)
    mod=.86+.187*np.sin(38.5*s-17.2*s*s-.61*a)
    water=ease(7.*(narrow+.218+.24*s-radius))*ease(10.*(.96-rad))
    core=ease(5.11*(narrow-radius+.13))*mod
    gas=water*cone*(.68+.33*b+.35*fringe)*(.521+.48*axial)
    heat=cone*core*axial*ease(4.91*(.76-.673*s+mix+.15*d))
    return gas,heat


def vent(x,y,z):
    # 低温パージの流れに沿った巻き込み。
    noise=Turbulence(835)
    s=.5-.5*z
    a=noise(4.*x,6.*y,9.*s)
    b=noise(x*12.+a,11.*y,25.*s)
    c=noise(21.*x+b,22.*y+a,37.*s)
    f=.27*a+.134*b+.075*c
    u=x-s*(.18*a+.08*c)
    v=y+.16*a+.067*b
    r=np.hypot(u,v)
    den=ease((.092+s*(.68+f)-r+.096*f)*8.)*ease(6.*(1.-s+f))*ease(31.*s)
    den*=ease(6.*(.97-s))*ease(7.*(.97-r))
    return den*np.clip(.68-.512*s+f,.0,1.),den*ease(2.*(f+.24))


def fields(kind):
    if kind==4:
        shape=(124,124,268)
    elif kind==5:
        shape=(84,84,136)
    else:
        length=(152,138,170,122)[kind]
        shape=(length,)*3
    x,y,z=[np.linspace(-1.,1.,n,dtype='f') for n in shape]
    both=np.empty((2,)+shape,dtype='f')
    for i in range(0,len(x),16):
        cut=slice(i,i+16)
        a=x[cut,None,None],y[None,:,None],z[None,None,:]
        both[:,cut]=jet(*a) if kind==4 else vent(*a) if kind==5 else boil(kind,*a)
    both[both<.001]=0.
    return both


def bake(kind):
    import openvdb
    root=directory()
    root.mkdir(exist_ok=True,parents=True)
    path=root/(TILES[kind]+'.vdb')
    mark=path.with_suffix('.json')
    if mark.exists() and path.exists():
        row=json.loads(mark.read_text())
        if row['sha256']!=hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError('噴流のキャッシュが変化')
        return row
    grids=[]
    both=fields(kind)
    for name,values in zip(('density','mixing'),both):
        grid=openvdb.FloatGrid()
        grid.name=name
        grid.gridClass=openvdb.GridClass.FOG_VOLUME
        grid.copyFromArray(values,ijk=tuple(-n//2 for n in values.shape))
        grid.prune()
        grids.append(grid)
    tmp=path.with_suffix('.next.vdb')
    openvdb.write(str(tmp),grids=grids)
    tmp.replace(path)
    row=dict(name=path.name,shape=list(both.shape[1:]),active=grids[0].activeVoxelCount(),
             peak=float(both[0].max()),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    mark.write_text(json.dumps(row,indent=2))
    return row


if __name__=='__main__':
    for index in range(len(TILES)):
        print(bake(index),flush=True)
