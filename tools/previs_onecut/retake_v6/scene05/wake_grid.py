"""5基の混合層から太い一本の後流を作る。容積内の密度と反応帯を個別に格納する。"""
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
VDB=OUT/'column.vdb'

def shapes(x,y,z):
    # z はノズルから下方への距離。中央と4本を区別できる上流から、空気を巻き込む外縁へ。
    from weather_grid import Turbulence,ease
    source=Turbulence(19721119)
    t=z/L
    wind=ease((z-16.)/102.)
    s=1./(1.+t*.84)
    u=x+wind*(1.75+1.83*np.sin(z*.061))
    v=y+wind*(2.3+1.28*np.cos(z*.091))
    n0=source(.237*u*s,.271*v*s,.15*z)
    n1=source(.332*v*s,.413*u*s,.271*z+7.)
    n2=source(1.16*u+1.2*n0,1.16*v+n1,.642*z)
    n3=source(1.91*v+n2,1.97*u+.73*n0,1.538*z+.57*n1)
    n4=source(.469*u+n1,.583*v+n2,.269*z+.612*n2)
    width=.14+.067*z
    edge=(.493*n0+.361*n1+.198*n2+.083*n3+.242*n4)
    u=u+width*(.57*n0+.28*n3)
    v=v+width*(.44*n1+.28*n2)
    rad=np.hypot(u,v)
    # 多噴流の外周と軸の芯で異なる速度の渦を混ぜる。
    stem=np.zeros_like(rad)
    cinder=np.zeros_like(rad)
    for i,(a,b)in enumerate([(0.,0.),(5.135,0.),(-5.135,0.),(0.,5.135),(0.,-5.135)]):
        join=1.-.46*ease((z-13.)/36.)
        d=np.hypot(u-a*join,v-b*join)
        ang=np.arctan2(u-a*join,v-b*join)
        e=.35*np.sin(5.*ang+.76*n4+.23*z+i)
        fraction=ease((z-1.2)/14.)
        plume=1.47+z*.101+fraction*(.25+.31*np.cos(.912*z+i)+e+.67*edge)
        stem=np.maximum(stem,ease((plume+width*.389+width*edge-d)/(.789+width*.69)))
        cinder=np.maximum(cinder,ease((plume+width*1.11+width*edge-d)/(1.32+width*.94)))
    blaze=ease((z-.69)/11.)*(1.-ease((z-47.)/62.))
    annulus=ease((6.12+width*1.11+width*edge-rad)/(1.42+.91*width))*ease((z-3.)/13.)
    mixing=blaze*(.84*stem+.40*annulus)*np.clip(.79+.47*n2+.31*n0+.32*n4-.32*t,.023,1.17)
    mask=ease((z-1.2)/8.4)*(1.-ease((z-78.)/58.))
    core=mask*(.59*cinder+.26*annulus+.33*stem)
    soot=ease((6.63+1.56*width+1.27*width*edge-rad)/(1.87+.86*width))*mask
    rind=soot*(1.-.86*stem)*np.clip(.47+.349*n3+.514*n2+.196*n0,.0,1.)
    fade=ease((R-.31-np.hypot(x,y))/3.71)
    return fade*(core+rind*.90),fade*mixing,fade*rind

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
