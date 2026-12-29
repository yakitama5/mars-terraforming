"""CPU の三角面上で月面の太陽遮蔽とカメラへの投影を比較。"""
from pathlib import Path
import sys
import cv2
import json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'scene06'))
import deposit
deposit.choose(10)
from deposit import topo,read
from scree import OUT,BED,BASIS,C,CENTRES,prepare

SUN=-topo.sun()
DST=OUT/'life31'


def shadow(surface,p):
    peak=np.full(len(p),-.5)
    for j in range(0,350,25):
        q=p[:,None,:]+SUN*(.001*np.arange(j+1,j+26))[:,None]
        peak=np.maximum(peak,(surface.sample(q[:,:,0],q[:,:,1])-q[:,:,2]).max(1))
    return peak>0.


def draw(f,t=212):
    camera=read(OUT/f'scene06/masterV6_01/frames/{t:04}.json')['camera']
    world=np.array(camera['camera_world'])
    proj=np.array(camera['projection'])
    eye=world[:3,3]/14.5
    goal=world[:3,:3].T@(C-eye)
    cent=(goal[:2]/-goal[2]*[640*proj[0,0],-360*proj[1,1]]+[640,360]).round()
    y,x=np.mgrid[-46:46,-48:48].reshape(2,-1)
    rays=np.stack([((x+cent[0]+.5)/640-1)/proj[0,0],(1-(y+cent[1]+.5)/360)/proj[1,1],-np.ones_like(x)],1)@world[:3,:3].T
    near=-goal[2]-.51
    lo=np.full(len(y),near)
    hi=lo+.99
    for j in range(18):
        mid=(hi+lo)*.5
        q=eye+mid[:,None]*rays
        mask=q[:,2]<f.sample(*q[:,:2].T)
        hi[mask]=mid[mask]
        lo[~mask]=mid[~mask]
    dz,dx=np.gradient(f.z,f.a,f.a)
    base=f.z
    q[:,2]=f.sample(*q[:,:2].T)
    dark=shadow(f,q)
    f.z=dx
    nx=-f.sample(*q[:,:2].T)
    f.z=dz
    ny=-f.sample(*q[:,:2].T)
    f.z=f.albedo
    tone=f.sample(*q[:,:2].T)
    f.z=base
    light=np.stack([nx,ny,np.ones_like(nx)],1)
    light/=np.linalg.norm(light,axis=1)[:,None]
    value=np.clip((light@SUN).clip(0)*~dark*(1+tone)+.022,0,1)
    return (np.sqrt(value).reshape(92,96)*250).astype('uint8')


def test():
    f=topo.Floor()
    u,v=np.mgrid[-.046:.0461:.002,-.119:.1191:.002].reshape(2,-1)
    xy=(C+u[:,None]*BASIS[0]+v[:,None]*BASIS[1])[:,:2]
    def test_shadow():
        return float(shadow(f,np.c_[xy,f.sample(*xy.T)]).mean())
    before=f.sample(*CENTRES[:,:2].T)
    samples=[206,212,218,224]
    board=[np.hstack([draw(f,t) for t in samples])]
    visible=[test_shadow()]
    old=f.z.copy()
    stats=prepare(f)
    j,i=np.nonzero(old!=f.z)
    assert f.a[j.min()]>2.8 and f.a[i.max()]<-2.4
    # 実際の砂・竿・両支持脚・全239340粒の接地点、2本の弾道の平面上の全区間を検査。
    clumps=np.load(BED/'clumps.npy')
    assert (clumps[:,1]+clumps[:,2]).max()<2.3
    for x,y,_ in deposit.feet.values():assert abs(y)+.22<1.
    pole=np.load(deposit.HOME/'survey01/flag.npy')
    shaft=pole[pole[:,2]<.24]
    assert max(abs(shaft[:,1]))<1.
    paths=OUT/'scene06/flights10/paths.npz'
    with np.load(paths)as p:
        born,first,second,edge=(p[k]for k in ('born','first','second','edge'))
        assert len(born)==239340
        assert max(float(np.max(abs(p[name][:,1]))) for name in ('p','q','rest'))<1.
        g=deposit.eject06.Ground()
        g.f=f
        g.flat=f.z.ravel()
        g.delta=(f.settled-f.z).ravel()
        hit=g.clearance(p['p'],p['v'],born,first,edge)
        bounce=g.clearance(p['q'],p['rebound'],born+30*first,second,edge)
        x,y,z=p['rest'].T
        errors=[float(np.max(abs(e))*1000)for e in (hit,bounce,z-f.sample(x,y,True)-edge)]
        assert max(errors)<.00002
    stats.update(support_mm=errors,ground_y_min=float(f.a[j.min()]),particles=len(born))
    after=f.sample(*CENTRES[:,:2].T)
    assert np.array_equal(before,after)
    board.append(np.hstack([draw(f,t)for t in samples]))
    visible.append(test_shadow())
    cv2.imwrite(str(DST/'sun.png'),cv2.resize(np.vstack(board),None,fx=3,fy=3,interpolation=cv2.INTER_NEAREST))
    assert visible[1]<.09
    stats.update(shadow_fraction=visible,centres_unchanged=True)
    print(stats,flush=True)
    (DST/'scree_check.json').write_text(json.dumps(stats,indent=2))

if __name__=='__main__':test()
