"""支持腕端で一コマ光る箇所の実際の部品・軸位置を確認する。"""
from timeline import *
import numpy as np
from front_faces import front_faces
sys.path.insert(0,str(SRC/'scene05'))
from release_contact import place

def trace(take,f):
    p=OUT/'scene05'/take
    a=read(p/f'frames/{f:04}.json')['camera']
    I=get(p/f'frames/{f:04}.png')@[.0722,.7152,.2126]
    O=read(OUT/'scene05/previewJet12/qa/rail.json')['pad_origin']
    angle=np.deg2rad(153.)
    c,s=np.cos(angle),np.sin(angle)
    R=np.array([[c,-s,0],[s,c,0],[0,0,1.]])
    M=np.array(a['camera_world'])
    z=dict(np.load(p/'release.npz'))
    j=np.flatnonzero(z['frames']==f).item()
    points,faces,local,ids=[],[],[],[]
    count=0
    for i in range(4):
        k=f'jaw{i}_'
        for b,name in enumerate(z[k+'names']):
            q=z[k+str(b)]
            u=place(z,k,q,b==1)[j]+[0.,0.,z['heights'][j]]
            X=((u@R.T+O-M[:3,3])@M[:3,:3])*[1,-1,-1]
            points.append(X)
            local.append(q)
            tri=z[k+str(b)+'_faces']
            faces.append(tri+count)
            ids.extend([str(name)]*len(tri))
            count+=len(q)
    yy,xx=np.mgrid[247:264,517:547]
    axy=np.c_[xx.ravel(),yy.ravel()]
    tri=np.vstack(faces)
    hits,bary,dist=front_faces(np.vstack(points),tri,axy+.5,854*a['lens_mm']/a['sensor_mm'],[427,240])
    v=I[yy,xx].ravel()
    records=[]
    for name in np.unique(np.array(ids)[hits[hits>=0]]):
        mask=(hits>=0)&(np.array(ids)[hits]==name)
        tmp=mask&(v>175)
        if not tmp.any():tmp=mask
        loc=np.einsum('ijk,ij->ik',np.vstack(local)[tri[hits[tmp]]],bary[tmp])
        records.append(dict(name=str(name),samples=int(mask.sum()),bright=int((v[mask]>175).sum()),
                           y=float(v[mask].mean()),local=np.percentile(loc[:,0],[5,50,95]).tolist()))
    print(f,int((v>175).sum()),[(r['name'],r['samples'],r['bright'],round(r['y']),np.round(r['local'],2).tolist())for r in records])
    return records

if __name__=='__main__':
    data={str(f):trace(sys.argv[1],f)for f in (347,348,349)}
    dump(OUT/'master_tests/reflectance'/('glint-'+sys.argv[1]+'.json'),data)
