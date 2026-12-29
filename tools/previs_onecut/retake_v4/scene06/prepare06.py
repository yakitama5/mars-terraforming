"""署名付き前作と地面の試算、最初の姿勢の到達性を検査。"""
from topography06 import *
def inputs():
    h,design=check()
    checks=read(LAST5/'qa/validation.json')
    for r,items in [(BASE,checks['sources']),(LAST5,checks['files'])]:
        for p,v in items.items():assert sha(r/p)==v,p
    seal(HOME/'input.json',dict(v3=design,source=sha(RAW),land=sha(LAND),prior=sha(LAST5/'handoff.json'),approved=read(SRC6.parent/'scene05/review.json')['finals'][-1],manifest=sha(LAST5/'qa/validation.json'),reference=sha(HOME/'references/AS11-40-5878.jpg')))
    return h
def initial():
    h=inputs()
    sc=h['lunar']['camera']
    view=np.linalg.inv(sc['camera_world']);lens=sc['lens_mm']
    def project(p):
        x,y,z=(view@np.r_[p*S,1])[:3]
        return [640-1280*lens*x/z/36,360+1280*lens*y/z/36]
    F=Floor();d=sun()
    def cast(p):
        times=np.arange(0,10.,.01)
        line=p[None,:]+d[None,:]*times[:,None]
        hits=line[:,2]-F.sample(*line[:,:2].T)
        idx=int(np.flatnonzero(hits<0)[0])
        lo=times[idx-1];hi=times[idx]
        for i in range(25):
            q=(lo+hi)/2;w=p+q*d
            if F.sample(*w[:2])<w[2]:lo=q
            else:hi=q
        return dict(position=w.tolist(),pixel=project(w))
    z=read(DIR/'geometry.json')['z']
    positions=[];shadows=[]
    for f in np.arange(-16.,376.01,.125):
        P,D,M=pose(f,z)
        assert min(M.values())>0,(f,M)
        positions.append([f,*M.values()])
        if f in [15,30,54,72,82,85,90,92,94,96,100]:
            p=planted(f,z)
            shadows.append(dict(t=f,shaft=p.tolist(),tip=project(p),projected={k:cast(P[k])for k in ('LeftHand','RightHand','RightForeArm','LeftForeArm','Head')}))
    r=np.array(positions)
    info=dict(margins={k:[float(r[r[:,j].argmin(),0]),float(r[:,j].min())]for j,k in enumerate(M,1)},shadows=shadows,checks=len(r),soil=sha(DIR/'floor.npz'))
    dump(HOME/'survey01/preflight.json',info)
    print('VERIFIED',info['margins'],shadows[4])
if __name__=='__main__':initial()
