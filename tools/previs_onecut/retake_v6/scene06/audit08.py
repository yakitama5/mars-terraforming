"""旧F183の本番カメラで三歩の8溝を投影し、実断面の深さを照合する。"""
from tracks08 import TRACKS,deposit,stamp07,read,dump,topo,np,sha,spectrum

def audit():
    deposit.choose(8)
    bed=deposit.ground.DIR
    f=topo.Floor()
    path=deposit.OUT/'sand07/frames/0183.json'
    camera=read(path)['camera']
    projection=np.array(camera['projection'])@np.linalg.inv(camera['camera_world'])
    footprints=[]
    for step in TRACKS:
        cx,cy,angle=step
        c,s=np.cos(angle),np.sin(angle)
        centres=np.array([k[0] for k in stamp07.BARS])*.001
        x=cx-s*centres
        y=cy+c*centres
        q=np.c_[x,y,f.sample(x,y),np.ones_like(x)/14.5]@projection.T
        xy=q[:,:2]/q[:,3,None]*[640,-360]+[640,360]
        spacing=np.linalg.norm(np.diff(xy,axis=0),axis=1)
        v=np.arange(-.145,.145,.00025)[None,:]
        u=np.linspace(-.012,.012,25)[:,None]
        z=1000*f.sample(cx+c*u-s*v,cy+s*u+c*v).mean(0)
        depth=[]
        for centre in centres:
            r=abs(v.ravel()-centre)
            depth.append(float(z[(r>.013)&(r<.016)].mean()-z[r<.004].mean()))
        pitch=spectrum(f,step)
        assert len(depth)==8 and min(depth)>2. and abs(pitch-34)<.2
        footprints.append(dict(centre=step,pitch_mm=pitch,depth_mm=depth,centres_px=xy.tolist(),spacing_px=spacing.tolist()))
    with np.load(deposit.OUT/'flights07/paths.npz')as a,np.load(deposit.OUT/'flights08/paths.npz')as b:
        for key in ('born','p','v','edge','level','size'):assert np.array_equal(a[key],b[key])
        changes={key:int((a[key]!=b[key]).sum()) for key in ('first','stop')}
    dump(bed/'audit08.json',dict(ground=sha(bed/'floor.npz'),camera=sha(path),tracks=footprints,flight_changes=changes))
    print('VERIFIED',changes,[r['pitch_mm']for r in footprints])

if __name__=='__main__':audit()
