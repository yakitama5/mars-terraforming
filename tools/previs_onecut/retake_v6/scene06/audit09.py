"""I16。実地形の溝の間隔とF183における各歩の画面位置。"""
from trail09 import deposit,topo,read,dump,sha,np,LEFT,SHARP,right,stamp07


def audit():
    deposit.choose(9)
    bed=deposit.ground.DIR
    floor=topo.Floor()
    reference=deposit.OUT/'sand08/frames/0183.json'
    camera=read(reference)['camera']
    m=np.array(camera['projection'])@np.linalg.inv(camera['camera_world'])
    records=[]
    for j,step in enumerate((*right.TRACKS,*LEFT[:SHARP])):
        cx,cy,t=step
        v=np.array([k[0] for k in stamp07.BARS])*.001
        if j>=len(right.TRACKS):v=-v
        x,y=cx-np.sin(t)*v,cy+np.cos(t)*v
        p=np.c_[x,y,floor.sample(x,y),v*0+1/14.5]@m.T
        q=p[:,:2]/p[:,3,None]*[640,-360]+[640,360]
        pitch=right.spectrum(floor,step)
        assert abs(pitch-34)<.2
        records.append(dict(centre=step,pitch_mm=pitch,centres_px=q.tolist(),
                         spacing_px=np.linalg.norm(np.diff(q,axis=0),axis=1).tolist()))
    with np.load(deposit.OUT/'flights08/paths.npz')as old,np.load(deposit.OUT/'flights09/paths.npz')as new:
        diff={k:int(np.count_nonzero(old[k]!=new[k]))for k in ('born','p','v','size','first','stop')}
    assert not any(diff[k] for k in ('born','p','v','size'))
    dump(bed/'audit09.json',dict(ground=sha(bed/'floor.npz'),reference=sha(reference),
                                  right=records[:3],left=records[3:],flight_changes=diff))
    print('VERIFIED',len(records),diff,flush=True)

if __name__=='__main__':audit()
