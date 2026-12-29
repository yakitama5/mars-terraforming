"""露光内で別の粒の軌道が折れ線に見える場合、発生面で移動できる範囲から解を選ぶ。"""
import numpy as np
from survey_rail import matrix,OUT,read,dump

def launch():
    folder=OUT/'scene05/previewJet05'
    keys=read(folder/'keys.json')
    origin=np.array(read(folder/'frames/0740.json')['vfx']['front']['reference'])
    n=974
    rng=np.random.default_rng(76)
    d=rng.uniform(.73,6.82,n)
    d[::9]=rng.uniform(.164,.82,len(d[::9]))
    born=rng.uniform(303.,366.,n)
    life=rng.uniform(7.,28.,n)
    radius=rng.uniform(.0016,.013,n)
    radius[::9]*=.43
    base=np.stack([rng.uniform(-1.,1.41,n)*d,rng.uniform(-.81,.27,n)*d+np.maximum(0.,344.-born)*.25,-d],axis=1)
    velocity=rng.normal(size=(n,3))*[1.31,1.37,.378]+[-2.31,2.04,.51]
    velocity[::9]*=.32
    g=np.array([1.11,-.66,2.91])
    gap=[]
    samples=[]
    i=59
    assert 357.<born[i]+life[i]<359.
    positions=np.array([(x,y,0.)for x in np.arange(-9,10)*.016 for y in np.arange(-9,10)*.016])
    for frame in range(738,746):
        t=frame-387
        age=(t-born)/30.
        pts=base+velocity*age[:,None]+g*.5*age[:,None]**2
        v=velocity+age[:,None]*g
        candidates=pts[i]+positions
        def project(sub):
            k=int((frame+sub-16.125)*8)
            rot=matrix(np.array([keys[f'rotation_quaternion[{j}]'][k][1]for j in range(4)]))
            pos=np.array([keys[f'location[{j}]'][k][1]for j in range(3)])
            focal=keys['lens[0]'][k][1]*854./36.
            def coordinates(points):
                q=(points@origin[:3,:3].T+origin[:3,3]-pos)@rot
                return [427.,240.]+q[:,:2]/np.maximum(.001,-q[:,2,None])*[focal,-focal],-q[:,2]
            return coordinates(pts+v*sub/30.),coordinates(candidates+v[i]*sub/30.)[0]
        paths=[project(sub)for sub in [-.25,0.,.25]]
        ((coords,depth),_)=paths[1]
        visible=(depth>.02)&(age>0.)&(age<life/30.)&(np.abs(coords[:,0]-427.)<590)&(np.abs(coords[:,1]-240.)<410)
        visible[i]=False
        dist=np.min(np.stack([
           (np.linalg.norm(c[:,None,:]-u[visible],axis=2)-710.*(radius[visible]/depth[visible]+radius[i]/depth[i])[None,:]).min(1)
           for _,c in paths for (u,z),_ in paths]),axis=0)
        if frame<=744:gap.append(dist)
        samples.append([frame]+[paths[k][0][0][[59,257]].tolist()for k in range(3)])
    axis=np.linalg.norm(positions,axis=1)
    separation=np.min(gap,axis=0)
    k=int(np.argmax(np.minimum(separation,14.)-axis*38.))
    original=separation[np.argmin(axis)]
    assert separation[k]>5. and original<0.,(original,separation[k])
    record=dict(particle=i,contact=257,point=base[i].tolist(),correct=positions[k].tolist(),birth_frame=born[i]+387,
        death_frame=born[i]+life[i]+387,original_px=original,new_px=separation[k],crossings=samples)
    print('VERIFIED',record['correct'],original,separation[k],record['death_frame'])
    dump(OUT/'scene05/framing/firebrand.json',record)

if __name__=='__main__':launch()
