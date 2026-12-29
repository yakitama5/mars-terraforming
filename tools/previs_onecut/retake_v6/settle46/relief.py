"""足裏の接平面上で両脇、つま先とかかとに崩れた粉を戻す。"""
from pathlib import Path
import hashlib
import numpy as np
import scree
from scree import C,BASIS,smooth,OUT
from settle46.envelope import cone_cap
DIR=Path(__file__).resolve().parent
DEST=OUT/'settle46'
STEP=.0025
SIZE=182

def perimeter(u,v):
    return .0265+.0052*np.sin(v*71.4+np.sin(112*v)+27*u)+.0026*np.cos(143*v-77*u)

def cones():
    a=STEP*np.arange(-SIZE,SIZE+1)
    x,y=a[None,:],a[:,None]
    seeds=(np.abs(np.abs(x)-perimeter(x,y))<=STEP/2)&(abs(y)<.1238)
    # 前後も中央の型につなげる。幅はつま先に近い側で細くなる。
    seeds|=(abs(x)<=.029)&(abs(abs(y)-.1225)<.0005)
    h=.00465+.00159*np.sin(84*y+41*x)+.00073*np.cos(142*x-174*y)
    cap=cone_cap(h,seeds,STEP,.433)
    return cap

def sample(grid,u,v):
    x=np.clip(u/STEP+SIZE,0,2*SIZE-1.e-6)
    y=np.clip(v/STEP+SIZE,0,2*SIZE-1.e-6)
    i=x.astype(int)
    j=y.astype(int)
    tx,ty=x-i,y-j
    return ((1-tx)*grid[j,i]+tx*grid[j,i+1])*(1-ty)+((1-tx)*grid[j+1,i]+tx*grid[j+1,i+1])*ty

def collapse(field):
    axis=field.a
    ix=slice(*np.searchsorted(axis,C[0]+np.array([-.347,.286])))
    iy=slice(*np.searchsorted(axis,C[1]+np.array([-.368,.366])))
    x=axis[None,ix].astype(float)-C[0]
    y=axis[iy,None].astype(float)-C[1]
    z=field.z[iy,ix]
    albedo=field.albedo[iy,ix]
    inv=np.linalg.inv(BASIS[:,:2])
    u=x*inv[0,0]+y*inv[1,0]
    v=x*inv[0,1]+y*inv[1,1]
    plane=C[2]+u*BASIS[0,2]+v*BASIS[1,2]
    # すでに沈んだ中央の踏み溝を残す。端へ行くほど粒の間に崩落物を入れる。
    clay=.49*np.sin(85*u+42*v+1.8*np.cos(25*v))+.54*np.sin(73*u-121*v+np.cos(57*u))+.57*np.cos(52*u+63*v)
    depth=sample(cones(),u,v)
    co=np.maximum(abs(u)-.028,0.)
    end=np.maximum(abs(v)-.122,0.)
    tilt=.069*np.sign(u)*co+.184*np.sign(v)*end
    rim=np.hypot(co,end)
    surface=plane+depth+tilt+.00091*clay
    dist=surface-z
    # 広い山を削り、底では砂が溝を浅く埋める。元のなだらかな外側に滑らかに戻す。
    cap=.5*(dist-np.hypot(dist,.0055))
    fill=smooth((.073-rim)/.042)
    edge=np.hypot(abs(u),np.maximum(0.,abs(v)-.116)*1.22)
    weight=smooth((edge-.0133-.0023*clay)/.038)
    fade=smooth((.251-rim)/.098)*smooth((.25-x)/.072)*smooth((x+.338)/.058)*smooth((.345-abs(y))/.062)
    gain=weight*fade
    dz=gain*(cap+(dist-cap)*fill)
    assert np.all(dz[(abs(u)<.009)&(abs(v)<.126)]==0)
    z+=dz
    albedo+=gain*(.048*clay-.033-albedo)*smooth((.151-rim)/.058)
    return dict(points=int(np.count_nonzero(dz)),size=[float(dz.min()),float(dz.max())],
        raised=int((dz>0).sum()),solver=hashlib.sha256((DIR/'envelope.py').read_bytes()).hexdigest(),
        operation=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())

def apply():
    scree.collapse=collapse
