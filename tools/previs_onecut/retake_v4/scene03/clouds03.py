"""巻雲の前縁と厚みのある内層を同じ座標で解き、+Y側から銀色の散乱を積分。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source03 import *
sys.path.insert(0,str(BASE/'v3'))
import weather_grid as grid
import numpy as np

def weather():
    return CACHE/'clouds'/sha(Path(__file__))[:16]

old=grid.cirrus
def billows(kind,x,y,z):
    feather=old(kind,x,y,z)
    noise=grid.Turbulence(735+kind*631)
    u,v,w=x/53.,y/31.,z/14.
    phase=kind*13.6
    a=noise(u*.61+phase,v*.52,w*.34)
    b=noise(u*.83,v*.72+phase,w*.72+17.4)
    p=u+.55*a+.093*np.sin(u*3.4+w*1.7)
    q=v+.49*b-.3*np.cos(p*1.4)
    r=w+1.21*a+.38*b+.42*np.sin(2.2*u+2.3*v+phase)
    body=noise(p*.77+3,q*.55-12,r*.55)
    fold=noise(p*1.71,q*1.11,r*1.2+13)
    curl=noise(p*2.4+4,q*2.7,r*3.4)
    edge=noise(p*7.4,q*6.6,r*8.9)
    base=.42+body*.8+fold*.47+curl*.29-.57*q*q-.44*(r+.25*fold)**2
    vapor=grid.ease((.9-base)*1.45)
    core=np.maximum(0.,base+vapor*(.16*edge+.19*curl))
    core*=grid.ease((501.-abs(x))/136.)*grid.ease((36.-abs(y))/10.)*grid.ease((45.-abs(z))/10.)
    if not kind:
        pieces=grid.ease((.52+noise(u*.56,8.1,4.9)+.19*fold)*1.5)
        return np.asarray((feather*1.4+core**1.48*.24)*(.07+.93*pieces),'f')
    # 集まった積雲。風下の薄い端と、影になる平らな雲底を巻雲の繊維から分ける。
    if kind==1:
        lobes=[(-345,5,-4,78,16,9),(-243,-8,-6,43,22,12),(-188,7,-6,62,19,9),
               (-144,2,-8,79,24,16),(-91,11,1,46,21,21),(-42,3,4,41,24,19),
               (-28,-4,18,26,17,16),(9,2,12,41,20,16),(51,-7,1,55,21,19),
               (6,-13,-9,77,17,11),(100,8,-6,57,16,11),(171,5,-8,40,13,7),
               (228,10,-3,24,14,5),(257,8,-4,21,14,4),(307,3,3,18,12,4)]
    else:
        lobes=[(-400,0,3,96,17,8),(-277,0,-1,69,20,13),(-158,3,-5,32,19,8),
               (65,2,-2,67,22,12),(134,1,1,51,18,15),(202,7,-4,48,22,10),
               (293,6,5,50,18,9),(337,2,1,87,22,16),(381,-7,-3,85,18,12)]
    field=np.zeros_like(feather)-2.
    xx=x+13*fold+5*curl
    yy=y+5*a+3*edge
    zz=z+5*b+4*fold+1.1*edge
    for X,Y,Z,A,B,C in lobes:
        if x.min()>X+2*A+25 or x.max()<X-2*A-25:continue
        field=np.maximum(field,1.-((xx-X)/A)**2-((yy-Y)/B)**2-((zz-Z)/C)**2)
    turbulence=noise(x/6.-.42*curl,y/6.+q,z/4.+fold)
    d=np.maximum(0.,field+.35*curl+.265*edge+.26*turbulence)
    d=d**1.48*grid.ease((501.-abs(x))/86.)*grid.ease((36.-abs(y))/7.)*grid.ease((45.-abs(z))/7.)
    return np.asarray(d+feather*(.067,.025)[kind-1]+core*.042,'f')


def light(i):
    path=weather()/(grid.NAMES[i]+'.vdb')
    meta=read(path.with_suffix('.json'))
    if 'lighting' in meta:return meta
    raw=grid.openvdb.read(str(path),'density')
    density=np.zeros(meta['shape'],'f')
    ijk=(-512,-38,-48)
    raw.copyToArray(density,ijk=ijk)
    # 銀の照り返しは奥と上から。低い見上げの角度でも厚い腹と明るい縁を分ける。
    tau=density[:,:,::-1].cumsum(axis=2)[:,:,::-1]
    far=density[:,::-1,:].cumsum(axis=1)[:,::-1,:]
    field=density*(.023+2.3*np.exp(-6.9*tau-2.1*far)+.58*np.exp(-4.6*far-3.5*tau))
    silver=grid.openvdb.FloatGrid()
    silver.name='silver'
    silver.gridClass=grid.openvdb.GridClass.FOG_VOLUME
    silver.copyFromArray(np.ascontiguousarray(field,'f'),ijk=ijk)
    silver.prune()
    tmp=path.with_suffix('.silver.vdb')
    grid.openvdb.write(str(tmp),grids=[raw,silver])
    tmp.replace(path)
    meta.update(sha256=sha(path),lighting='upper and far transmission')
    dump(path.with_suffix('.json'),meta)
    return meta

if __name__=='__main__':
    grid.cirrus=billows
    grid.folder=weather
    for i in range(3):
        grid.bake(i)
        print('VERIFIED',light(i),flush=True)
