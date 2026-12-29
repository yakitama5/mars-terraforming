"""5本の未混合の流れを長く保ち、流れ同士の間に筋状の空気の侵入域を作る。"""
from pathlib import Path
import sys
import hashlib
import json
import numpy as np

BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'assets/v6_retake_assets/scene05/wake'
TAGS=('density','mixing','soot')
DIMS=(192,192,436)
R=25.2
L=137.
STEP=(2*R/DIMS[0],2*R/DIMS[1],L/DIMS[2])
VDB=OUT/'curl09.vdb'

def shapes(x,y,z):
    # 5本の出口と混合部を同じ積に閉じず、流れの境界面、芯、細く残る煤を別々に積分する。
    from weather_grid import Turbulence, ease
    field=Turbulence(101271)
    bend=ease((z-14.)/105.)
    scale=1./(1.+z*.0051)
    u=x+bend*(1.7+2.1*np.sin(z*.054))
    v=y+bend*(2.2+1.57*np.cos(z*.072))
    drift=field(u*.356*scale,v*.315*scale,z*.053)
    curl=field(v*.489*scale,u*.57*scale,z*.079+1.7)
    warp=ease((z-2.4)/12.)*(.121+.018*z)
    a=u+warp*(.974*drift+.224*curl)
    b=v+warp*(.829*curl-.285*drift)
    rad=np.hypot(a,b)
    scale2=.93*scale
    folds=field(a*scale2,b*scale2,.077*z+.071*curl)
    fine=field(1.368*b-.24*curl,1.34*a+.29*folds,.201*z)
    swath=ease((z-2.)/12.)
    base=1.245+.077*z
    width=swath*(.39+.024*z)
    p=np.zeros_like(rad)
    hot=np.zeros_like(rad)
    coal=np.zeros_like(rad)
    for i,(ca,cb) in enumerate(((0.,0.),(5.135,0.),(-5.135,0.),(0.,5.135),(0.,-5.135))):
        join=1.+.065*ease(z/15.)-.31*ease((z-26.)/60.)
        dx=a-ca*join
        dy=b-cb*join
        radius=np.hypot(dx,dy)
        az=np.arctan2(dy,dx)
        # 油膜状の折り返しに縦方向の流れを持たせる。各ベルの位相は異なる。
        bands=(.51*np.cos(5*az+.109*z+.51*drift-1.117*i)
              +.37*np.sin(8*az-.094*z+1.61*i+.386*folds)
              +.19*np.cos(12*az+.051*z-.61*i+.35*fine))
        edge=base+width*(.74*bands+.42*drift+.59*folds+.16*fine)
        pad=.51+.029*z
        envelope=ease((edge+pad-radius)/(1.49*pad))
        ring=ease((edge+.143*width-radius)/pad)
        # 冷たい空気が中心まで一度に回らない。長く裂けるのは外周のせん断層。
        inner=ease((base*.803-radius)/pad)
        grooves=ease((.44*bands+.59*folds+.37*curl+.212*fine+.35)/.82)
        tongues=ring*(.266+.81*grooves)
        p=np.maximum(p,.772*envelope+.228*inner)
        hot=np.maximum(hot,.33*inner+.84*tongues)
        coal=np.maximum(coal,envelope*(1.-ring)*(.31+.97*grooves))
    shared=ease((z-17.)/29.)*ease((6.32+.097*z+width*drift-rad)/(1.61+.021*z))
    flow=ease((z-1.)/8.)*(1.-ease((z-73.)/58.))
    mix=ease((z-.72)/8.1)*(1.-ease((z-49.)/52.))
    soot=flow*coal*np.clip(.53+.32*drift+.48*folds+.315*fine,0.,1.)
    body=flow*(p+.26*shared)+.61*soot
    fire=mix*(.944*hot+.309*shared)*np.clip(.907+.421*folds+.225*curl+.172*fine,.08,1.339)
    # 高温の縦の流れの外側で、せん断による小さな巻き込みを別の長さで作る。
    # 方位ごとの縁の速度差で半径・軸方向の断面を回転し、冷気の谷に火が回り込む。
    # 黒い筋が画面の下まで一直線に伸びないよう、酸化した層とガスの混合層を分ける。
    rolling=Turbulence(86437)
    phi=np.arctan2(b,a)
    bias=rolling(u*.215,v*.213,z*.206)
    rz=rad-5.24-.083*z+1.02*drift
    active=ease((rz+3.3)/2.92)*ease((z-6.)/16.)*(1.-ease((z-57.)/37.))
    size=3.017+.016*z
    angle=z/size+1.16*drift+.717*curl+np.sin(phi*5.-.21*z)*.729
    dx=rz+.868*np.cos(angle)-.463*bias
    dz=2.8*np.sin(angle+.183*dx)
    sq=dx*dx+dz*dz
    spin=2.85*np.exp(-.142*sq)*(.641+.841*folds)
    band=dx*np.cos(spin)-dz*np.sin(spin)
    front=rolling(a*.74+band*.72,b*.62+.49*fine,z*.464+.29*dz)
    rush=ease((front-.086-.163*band+.272*curl+.34)/.683)
    warmed=rush*(1.-rush)*4.
    erosion=.942*active*ease((1.-rush)*1.104)
    fire*=1.-erosion
    body*=1.-.75*erosion
    soot*=1.-.659*erosion
    # 低温の巻き縁。広がったガスの範囲内でのみ散乱と二次燃焼を足す。
    apron=active*warmed*np.exp(-.33*(rz-.37)**2)*ease((folds+.989)/1.525)
    soot+=.62*apron*flow
    fire+=.47*apron*mix
    body+=.32*apron*flow
    fade=ease((R-.26-np.hypot(x,y))/3.1)
    return fade*body,fade*fire,fade*soot

def build():
    import openvdb
    sys.path.insert(0,str(BASE/'v3'))
    OUT.mkdir(exist_ok=True)
    path=VDB
    src=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if path.with_suffix('.json').exists():
        row=json.loads(path.with_suffix('.json').read_text())
        assert row['source']==src and row['sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
        return row
    x,y,z=[np.arange(-d//2,d//2,dtype='f')*k for d,k in zip(DIMS,STEP)]
    a=np.zeros((len(TAGS),*DIMS),'f')
    for i in range(0,len(x),12):
        a[:,i:i+12]=shapes(x[i:i+12,None,None],y[None,:,None],L*.5-z[None,None,:])
        print('STEP field',i+12,flush=True)
    a[a<.001]=0.
    assert np.isfinite(a).all()
    stem=[]
    for g,field in zip(TAGS,a):
        layer=openvdb.FloatGrid()
        layer.name=g
        layer.gridClass=openvdb.GridClass.FOG_VOLUME
        layer.copyFromArray(field,ijk=tuple(-n//2 for n in field.shape))
        layer.prune()
        stem.append(layer)
    tmp=path.with_suffix('.wip.vdb')
    openvdb.write(str(tmp),grids=stem)
    tmp.replace(path)
    row=dict(source=src,shape=DIMS,voxel=STEP,layers=TAGS,peak=[float(v.max())for v in a],
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),counts=[v.activeVoxelCount()for v in stem])
    path.with_suffix('.json').write_text(json.dumps(row,indent=2))
    return row

if __name__=='__main__':print('VERIFIED',build(),flush=True)
