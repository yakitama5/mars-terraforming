"""実格子から灯の見かけの円板を標本化。Blender同梱Python、描画なし。"""
from pathlib import Path
import json,sys
import numpy as np
import openvdb
HERE=Path(__file__).resolve().parent
P=HERE.parents[1]
V=P/'assets/v6_retake_assets'
sys.path.insert(0,str(P/'v3'))
import pressure


def smooth(x):
    t=np.clip(x,0.,1.)
    return t*t*t*(10.+t*(-15.+6.*t))


def ramp(x,a,b,c,d):
    return c+(d-c)*smooth((x-a)/(b-a))


def sample(n,points,name):
    # VDBは0.04m、セル中心間の三線形補間。外側は真空。
    grid=openvdb.read(str(pressure.volume(n)),name)
    assert np.allclose(grid.transform.voxelSize(),.04)
    u=points/.04
    lo=np.floor(u).astype('i')
    start=lo.min(axis=0)
    buf=np.zeros(lo.max(axis=0)-start+2,'f')
    grid.copyToArray(buf,ijk=tuple(map(int,start)))
    xyz=lo-start
    out=np.zeros(len(u))
    for offset in np.ndindex(2,2,2):
        w=np.prod(1.-abs(u-lo-offset),axis=1)
        out+=w*buf[tuple((xyz+offset).T)]
    return out


def trace(f,number=193,step=.02):
    row=json.loads((V/f'scene05/masterV6_01/frames/{f:04}.json').read_text())
    front=row['vfx']['front']
    bank=row['vfx']['return']
    ref=np.array(front['reference'])
    cam=np.array(row['camera']['camera_world'])
    eye=(cam[:3,3]-ref[:3,3])@ref[:3,:3]
    center=np.array([-1.74,.341,-4.17])
    d=center-eye
    proj=d@ref[:3,:3].T@cam[:3,:3]
    uv=.5+proj[:2]/(-proj[2])*row['camera']['lens_mm']/36.*[1.,-16/9]
    if front['flare']:
        np.testing.assert_allclose(uv,front['flare']['source_xy'],atol=1.e-5)
    # Eddy は遠方の吸収板と斑状の煤2層。灯までの光路と外接球の離隔を調べる。
    axis=d/np.linalg.norm(d)
    x=np.cross(axis,[0.,1.,0.])
    x/=np.linalg.norm(x)
    y=np.cross(axis,x)
    i=np.arange(number)
    r=.221*np.sqrt(i/number)
    theta=i*2.39996323
    target=center+np.outer(r*np.cos(theta),x)+np.outer(r*np.sin(theta),y)
    ray=target-eye
    ray/=np.linalg.norm(ray,axis=1)[:,None]
    # 球前面の最初の交差点で積分を止める。
    z=ray@d
    length=z-np.sqrt(z*z-d@d+.221**2)
    count=int(np.ceil(length.max()/step))
    ds=(length-.035)/count
    p=(eye+ray[:,None,:]*(.035+ds[:,None,None]*(np.arange(count)+.5)[None,:,None])).reshape(-1,3)
    assert p[:,2].min()>-7.72
    if front['actual_mass']>0.:
        t=(f-747)/30.
        for c,w in [((1.296-1.21*t,.861+.561*t,-3.685+.361*t),(1.39,1.045,1.341)),
                    ((.611-.779*t,.295+.91*t,-3.42+.164*t),(.959,.836,.783))]:
            assert np.linalg.norm(p-c,axis=1).min()>np.linalg.norm(w)*(1.+.25*t)*1.04
    n=front['frame']
    assert n==f-387 and pressure.validate(n)
    local=p+[0.,0.,4.88]
    den=sample(n,local,'density')
    wet=sample(n,local,'mist')
    mix=wet/(den+.001)
    cooling=.773*front['water_scatter']
    def column(field):
        return ds*field.reshape(number,count).sum(axis=1)
    # 手前層の低周波成分。Noiseの平均と上下限を分け、変動幅も残す。
    def layer(noise):
        shred=ramp(noise+.072*den,.454,.667,.145,1.881)
        raw=shred*den*ramp(mix,0.,.68,4.23,1.018)
        steam=ramp(noise,.296,.724,.42,1.16)*(.51*den+.41*wet)
        return column(front['actual_density']*((1.-cooling)*raw+cooling*steam))
    t=(f-715)/30.
    a=np.deg2rad(-47.)
    b=(p-[2.37-4.9*t,-1.56+1.816*t,-9.842+1.08*t])@np.array([
        [np.cos(a),-np.sin(a),0.],[np.sin(a),np.cos(a),0.],[0.,0.,1.]])/[1.48,1.35,1.17]
    # 確認した格子範囲はz=-72..71。補間幅も含めて重ならないことを確認。
    assert b[:,2].min()>72*.04
    tau=layer(.5)
    return dict(frame=f,uv=uv.tolist(),lamp=front['lamps'][0],rays=number,step=step,
        distance=float(np.linalg.norm(d)),bank_gap=float((b[:,2].min()-72*.04)*1.17),
        grid=json.loads(pressure.volume(n).with_suffix('.json').read_text())['sha256'],
        transmission=float(np.exp(-tau).mean()),tau=float(tau.mean()),
        range=[float(layer(s).mean()) for s in (0.,1.)],sd=float(tau.std()))


if __name__=='__main__':
    rows={}
    for f in range(718,741):
        data=rows[f]=trace(f)
        print(f,data['tau'],data['transmission'],flush=True)
    (V/'veiled47/paths.json').write_text(json.dumps(rows,indent=2))
