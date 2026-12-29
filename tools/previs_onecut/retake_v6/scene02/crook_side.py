"""保存済みの肩・腕の表面から検査用側面の見え方の上限を取る。"""
import json,sys,numpy as np
from pathlib import Path
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
profile=base/'cast05/profile'
meta=json.loads((profile/'0688.json').read_text())
cam=np.array(meta['camera'])
shots=[int(p.stem)for p in profile.glob('*.json')]
def probe(folder,quick=False):
    rows=json.loads((folder/'series.json').read_text())
    data=[]
    geo=np.load(folder/'mesh.npz')
    idx=geo['indices']
    faces=geo['all_faces']
    tr=np.searchsorted(idx,faces[np.isin(faces,idx).all(1)])
    for r in rows:
        f=r['frame']
        if quick and f not in shots:continue
        if not r['total']:continue
        arr=np.load(folder/('%05d.npz'%int(f*8)))
        p,m=arr['pts'],arr['matrix']
        eye=(np.linalg.inv(m)@cam[:,3])[:3]*1000.
        def project(x):
            world=x@np.transpose(m[:3,:3])*.001+m[:3,3]
            v=(world-cam[:3,3])@cam[:3,:3]
            return np.c_[v[:,:2]/-v[:,2:]*(854*meta['lens']/36)*[1,-1]+[427.,240.],1./(-v[:,2]*1000)]
        uv=project(p)[tr]
        mn,mx=uv[:,:,:2].min(1),uv[:,:,:2].max(1)
        for hit in r.get('sight',[]):
            v=hit['v']
            loc=np.searchsorted(idx,v)
            if (loc>=len(idx)).any() or (idx[loc]!=v).any():continue
            a,b=p[loc].astype(float).reshape(2,3,3)
            ends=[]
            for tri,face in ((a,b),(b,a)):
                for i in range(3):
                    delta=tri[i-1]-tri[i]
                    basis=np.column_stack((face[1]-face[0],face[2]-face[0],-delta))
                    if abs(np.linalg.det(basis))<1e-10:continue
                    q,s,u=np.linalg.solve(basis,tri[i]-face[0])
                    if min(q,s,u)>=-1.e-7 and q+s<=1+1.e-7 and u<=1+1.e-7:ends.append(tri[i]+u*delta)
            if len(ends)<2:continue
            screen=project(np.array(ends))
            test=project(np.linspace(ends[0],ends[-1],9)[1:-1])
            nearby=((mn<=screen[:,:2].max(0))&(mx>=screen[:,:2].min(0))).all(1)
            A,B,C=uv[nearby].transpose(1,0,2)
            dx=B-A
            dy=C-A
            def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
            den=cross(dx,dy)
            den[abs(den)<1e-14]=np.nan
            weight=cross(test[:,None]-A,dy)/den
            second=cross(dx,test[:,None]-A)/den
            valid=(weight>=0)&(second>=0)&(weight+second<=1)
            z=A[:,2]+weight*dx[:,2]+second*dy[:,2]
            near=np.where(valid,z,-np.inf).max(1)
            depth=1/test[:,2]-1/np.maximum(near,test[:,2])
            inside=((test[:,:2]>=0)&(test[:,:2]<[854,480])).all(1)
            kind=hit['kind']
            if kind=='other' and geo['skin'][v].max()>.1:kind='blend'
            data.append(dict(frame=f,kind=kind,px=float(np.linalg.norm(screen[0,:2]-screen[-1,:2])),
              visible=bool(((depth<.01)&inside).any()),inside=bool(inside.any()),uv=test[3,:2].tolist()))
    return data
def record(rows):
    result={}
    for k in ('skin','pelt','other','blend','all'):
        a=[r for r in rows if r['kind']==k or k=='all']
        b=[r for r in a if r['visible']]
        result[k]=[len(a),sum(r['inside']for r in a),len(b),max((r['px']for r in b),default=0.)]
    return result
quick='--quick'in sys.argv
old=probe(base/'crook01',quick)+probe(base/'crook05',quick)
new=probe(out,quick)
common={r['frame']for r in json.loads((base/'crook01/series.json').read_text())+json.loads((base/'crook05/series.json').read_text())}
report={}
for tag,frames in [('shots',shots),('common',common),('tail',[t for t in common if t>=691])]:
    report[tag]={name:record([r for r in data if r['frame']in frames])for name,data in [('old',old),('new',new)]}
    print(tag,report[tag],flush=True)
(out/('profile_quick.json' if quick else 'profile.json')).write_text(json.dumps(report,indent=2))
