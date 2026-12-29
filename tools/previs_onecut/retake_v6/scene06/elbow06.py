"""I09f。肩から前腕へ回り込む斜めの圧縮皺と、本番角度の可視面測定。"""
import numpy as np
from pathlib import Path
from flexion import raw,rig,pose,HOME,read,dump,sha,ease,deposit

def pressure(points,weights):
    result=np.zeros_like(points,dtype=float)
    # 曲げると内側から側面へ布が逃げ、外肘の頂点は張ったまま残る。
    for name,angle,seams in [
        ('RightArm',-2.87,[(.548,.074,.154,.0068),(.721,.058,.089,.0098),(.887,.064,-.129,.0094)]),
        ('RightForeArm',2.69,[(.085,.062,-.092,.0091),(.261,.049,.085,.0073),(.402,.08,.163,.0054)])]:
        m=np.array(rig[name]['rest'])
        axis=(points-m[:3,3])@np.linalg.inv(m[:3,:3]).T
        u=axis[:,1]/rig[name]['length']
        polar=np.arctan2(axis[:,0],axis[:,2])-angle
        phi=np.arctan2(np.sin(polar),np.cos(polar))
        ray=axis[:,[0,2]]@m[:3,[0,2]].T
        radius=np.linalg.norm(ray,axis=1)
        arm=weights[:,raw['groups'].index(name)]
        active=ease((arm-.12)/.61)*ease((1.65-abs(phi))/.73)*ease((.139-radius)/.031)
        if name=='RightArm':
            active*=ease((u-.29)/.22)*ease((1.07-u)/.17)
            active*=1.-ease((phi-.42)/.55)*ease((u-.72)/.20)
        else:
            active*=ease((u+.115)/.18)*ease((.636-u)/.22)
        for i,(centre,width,tilt,height) in enumerate(seams):
            t=(u-centre-tilt*phi-.039*np.sin(3.9*phi+i*1.48))/width
            shape=np.exp(-t*t)-.91*np.exp(-((t-1.12)*1.28)**2)
            stroke=active*height*shape*(.81+.19*np.cos(4*phi+i*1.62))
            result+=ray*(stroke/np.maximum(.039,radius))[:,None]
    return result*np.minimum(1.,.00978/np.maximum(1.e-8,np.linalg.norm(result,axis=1)))[:,None]

def visible(points,w,tri,soil,delta):
    # 蒸着前の型紙に対する線形スキニング試算。投影した三角面を手前から選別する。
    p,d,_=pose(128,soil)
    camera=read(deposit.OUT/'sand05/frames/0128.json')['camera']
    projection=np.array(camera['projection'])@np.linalg.inv(camera['camera_world'])
    eye=np.array(camera['camera_world'])[:3,3]/14.5
    xyz=np.zeros_like(points,dtype=float)
    shift=np.zeros_like(xyz)
    for i,name in enumerate(raw['groups']):
        if name not in p:continue
        start=np.array(rig[name]['rest'])[:3,3]
        xyz+=w[:,i,None]*((points-start)@d[name].T+p[name])
        shift+=w[:,i,None]*(delta@d[name].T)
    clip=np.c_[xyz*14.5,np.ones(len(xyz))]@projection.T
    xy=clip[:,:2]/clip[:,3,None]*[640,-360]+[640,360]
    grid=np.mgrid[354:400,682:731][::-1].reshape(2,-1).T+.5
    depth=np.full(len(grid),np.inf)
    ids=np.full(len(grid),-1)
    corners=xy[tri]
    for k in np.flatnonzero(((corners.max(1)>=[682,354])&(corners.min(1)<[731,400])).all(1)):
        a,b,c=corners[k]
        mat=np.array([b-a,c-a])
        if abs(np.linalg.det(mat))<1e-8:continue
        u,v=((grid-a)@np.linalg.inv(mat)).T
        z=np.c_[1-u-v,u,v]@clip[tri[k],3]
        take=(u>=0)&(v>=0)&(u+v<=1)&(z<depth)
        ids[take]=k
        depth[take]=z[take]
    def normal(q):
        a,b,c=q[tri[ids]].transpose(1,0,2)
        n=np.cross(b-a,c-a)
        return n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1.e-12)
    before,after=normal(xyz),normal(xyz+shift)
    angle=np.degrees(np.arccos(np.clip((before*after).sum(1),-1,1)))
    return dict(pixels=int((ids>=0).sum()),changed=int(((ids>=0)&(angle>5)).sum()),
                strong=int(((ids>=0)&(angle>15)).sum()))

def cache(index=6):
    assert index==6
    deposit.choose(index)
    bed=deposit.ground.DIR
    old=deposit.OUT/'bed05'
    soil=read(bed/'geometry.json')['z']
    assert soil==read(old/'geometry.json')['z']
    info=read(old/'flexion.json')
    assert info['cache']==sha(old/'flexion.npz') and info['pattern']==sha(HOME/'sky720/body.npz')
    with np.load(HOME/'sky720/body.npz')as src:
        points,weights,tri=src['points'],src['weights'],src['tri']
    assert points.shape==(39743,3) and weights.shape==(39743,len(raw['groups']))
    with np.load(old/'flexion.npz')as src:data=dict(src)
    activation=data['activation'][128*8+130,0]
    report={}
    for version in ('bed05','bed06'):
        if version=='bed06':data['Right']=pressure(points,weights)
        report[version]=visible(points,weights,tri,soil,data['Right']*activation)
    print(report,flush=True)
    assert report['bed06']['changed']>max(280,report['bed05']['changed']*2)
    size=np.linalg.norm(data['Right'],axis=1)*1000
    info['results']['Right'].update(moving=int((size>.5).sum()),maximum=float(size.max()))
    assert np.all(data['activation'][[329*8+130,360*8+130],0]==0)
    assert not (bed/'flexion.npz').exists()
    np.savez(bed/'flexion.npz',**data)
    info.update(source=sha(Path(__file__).with_name('flexion.py')),cache=sha(bed/'flexion.npz'),
                folds=sha(Path(__file__)),visible_f128=report)
    dump(bed/'flexion.json',info)
    print(info['results'],flush=True)

if __name__=='__main__':cache(6)
