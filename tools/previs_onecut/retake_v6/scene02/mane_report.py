"""腰革の両面・厚み、投影、速度と継ぎ目、耳の明暗を集計。../py.sh mane_report.py"""
import json
import numpy as np
import mane_probe as m
from mane_probe import out
def project(p,f):
    cam=json.loads((out.parent/f'grip07/frames/{f:04}.json').read_text())['camera']
    mat=np.array(cam['camera_world'])
    q=(p-mat[:3,3])@mat[:3,:3]
    return [427.,240.]+q[...,:2]/-q[...,2:]*cam['projection'][0][0]*427*[1,-1]

def norm(p):return np.linalg.norm(p,axis=-1)
def extract():
    m.load(0,655)
    z=np.load(out/'motion.npz')
    fs,p,idx,xyz=[z[k] for k in ('fs','p','idx','xyz')]
    assert np.array_equal(m.xyz[idx],xyz)
    mapping=np.full(len(m.xyz),-1)
    mapping[idx]=np.arange(len(idx))
    def follow(tr):
        _,_,ids,bary=tr
        assert min(mapping[ids])>=0
        return bary@p[:,:,mapping[ids]]
    def pick(x,h):
        loc=m.layers(x,h)
        assert loc[0][1]==1 and loc[1][1]==-1
        return [follow(loc[j]) for j in (0,1)]
    samples=[(-36,458),(-36,466),(-20,455),(-20,458),(0,450.3),(0,452.4),(20,455),(38,463),(38,466)]
    r=np.array([pick(x,h) for x,h in samples])
    thickness=norm(r[:,0]-r[:,1])*1000
    # 断面での外側の点を7本追跡、弦と中央の隔たりと投影の変化。
    strip=np.array([follow(m.layers(x,482)[0]) for x in range(-33,40,6)])
    h=strip[1:-1]
    a=strip[0]
    v=strip[-1]-a
    bow=norm(np.cross(h-a,v))/norm(v)*1000
    rows=[]
    for f in [612,624,639,654,655,656,685]:
        k=int(np.where(fs==f)[0][0])
        q=project(r[:,:,k],f)
        pix=norm(q[:,0]-q[:,1])
        # 盤面の急な折れを測るため縁の高さと輪郭の相対変位を記録する。
        screen=project(p[k],f)
        disp=norm(screen[0]-screen[1])
        rows.append(dict(f=f,thick=thickness[:,k].tolist(),apparent=pix.tolist(),bow=bow[:,k].max(0).tolist(),
                        region=[screen[0].min(0).tolist(),screen[0].max(0).tolist()],
                        p90=float(np.percentile(disp,90)),max_px=float(disp.max())))
    fine=(fs>=653.5)&(fs<=656.5)&(np.round(8*fs)==8*fs)
    delta=p[fine,0]-p[fine,1]
    speed=norm(np.diff(delta,axis=0))*1000
    dv=norm(np.diff(delta,axis=0,n=2))*1000
    series=json.loads((out/'series.json').read_text())
    summary=dict(n=len(series),old_min=min(x['old'] for x in series),old_max=max(x['old'] for x in series),
                 intersections=sum(x['new'] for x in series),flips=sum(x['flips'] for x in series),
                 cosine=min(x['minimum_cos'] for x in series),seam_mm=max(x['gap_mm'] for x in series),
                 moved_outside=max(x['unchanged_max'] for x in series),largest_mm=max(x['mm'] for x in series),
                 one_eighth_delta_mm=float(speed.max()),second_diff_mm=float(dv.max()),
                 ordered_pairs='new,original',samples_xz=samples,frames=rows)
    (out/'report.json').write_text(json.dumps(summary,indent=2))
    print({k:v for k,v in summary.items() if k!='frames'})
    for row in rows:
        print(row['f'],np.round(np.median(row['thick'],axis=0),2),np.round(np.median(row['apparent'],axis=0),2),
              np.round(row['bow'],2),round(row['p90'],2),round(row['max_px'],2))
if __name__=='__main__':extract()

def timing():
    before,after=[json.loads((out/f'legs{tag}.json').read_text()) for tag in ('','After')]
    def series(rows,field):return np.array([x[field] for x in rows])
    t=series(before,'source')
    f=series(before,'f')
    segment=(t>681.75)&(t<682)
    endpoints=np.flatnonzero((abs(t-681.75)<1.e-8)|(abs(t-682)<1.e-8))
    assert len(endpoints)==2
    a,b=endpoints
    def read_poses(rows,n):
        return np.array([r['pose'][n]['q'] for r in rows])
    quats=[read_poses(r,'R_Thigh') for r in (before,after)]
    unchanged=[n for n in before[0]['pose'] if n!='R_Thigh']
    other=max(np.max(abs(read_poses(before,n)-read_poses(after,n))) for n in unchanged)
    def unit(arr):return arr/norm(arr)[:,None]
    def detail(rows,q):
        dense=(f>=656.1875)&(f<656.234375)&(abs(f*1024-np.round(f*1024))<1.e-6)
        pos=series(rows,'world')[dense]
        proj=series(rows,'px')[dense,:2]
        left,right=unit(q)[endpoints]
        x=(t[a:b+1]-681.75)*4
        target=unit(left+x[:,None]*(right-left))
        deviation=np.max(norm(unit(q[a:b+1])-target))
        j=norm(np.diff(pos,axis=0)).argmax()
        feet=np.array([[k['mm'] for k in row['legs']] for row in rows])
        return dict(study=[f[dense][j],f[dense][j+1]],max_mm=float(norm(np.diff(pos,axis=0)).max()*1000),
                    max_z_mm=float(abs(np.diff(pos[:,2])).max()*1000),max_px=float(norm(np.diff(proj,axis=0)).max()),
                    support_min=feet[a:b+1].min(0).tolist(),clearance=feet[dense][j:j+2].tolist(),
                    nlerp_max=float(deviation))
    world=series(before,'world')-series(after,'world')
    def dif(ids):return float(norm(world[ids]).max()*1000)
    result=dict(endpoints=f[endpoints].tolist(),endpoint_mm=dif(endpoints),outside_mm=dif(~segment),
                other_quaternions=float(other),norm=norm(quats[0])[endpoints].tolist(),
                before=detail(before,quats[0]),after=detail(after,quats[1]))
    sync=np.load(out/'anchors.npz')
    rows=[]
    for frame,vals in zip(sync['frames'],sync['coords']):
        p,e,r=vals.transpose(1,0,2,3)
        rows.append(dict(frame=int(frame),root_max_mm=float(norm(p-r).max()*1e3),
                     max_root_lag_mm=float(norm(np.diff(p-r,axis=0)).max()*1e3),
                     max_tip_lag_mm=float(norm(np.diff(e-r,axis=0)).max()*1e3),
                     max_tip_lag_px=float(norm(np.diff(project(e,frame)-project(r,frame),axis=0)).max())))
    result['anchors']=rows
    (out/'kinematics.json').write_text(json.dumps(result,indent=2))
    print(result)

if __name__=='__main__':timing()
