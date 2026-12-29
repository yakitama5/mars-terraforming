"""稈と49小穂を分けて三角形の辺を重複なく測定する。"""
from bedding import *
import sys,json


def mesh():
    stem=np.load(EARTH/'stem.npz')
    xyz=stem['xyz']*SCALE
    f=stem['faces']
    e=np.concatenate([f[:,[i,(i+1)%3]]for i in range(3)])
    left,right=np.unique(np.sort(e,axis=1),axis=0).T
    def length(points):
        return np.linalg.norm(points[left]-points[right],axis=1)
    initial=length(xyz)
    assert initial.min()>0.
    def metrics(p):
        ratio=length(p)/initial
        def bounds(a):
            return dict(lo=float(a.min()),hi=float(a.max()),over=int((a>1.3).sum()),under=int((a<.7).sum()),count=len(a))
        return dict(stem=bounds(ratio[left<288]),ear=bounds(ratio[left>=288]))
    return xyz,metrics


def evaluate(method):
    r=read(BASE/'branch02/root-3694-121.json')
    xyz,metrics=mesh()
    root=np.asarray(r['root'])
    rest=support(xyz,root,r['azimuth'])
    rows={q['frame']:q for q in r['rows']}
    out=[]
    last=None
    for k in range(537*8,547*8+1):
        t=k/8
        if min(t,543)not in rows:continue
        p=method(xyz,root,121,rows[min(t,543)]['curve'],t,rest)
        m=report(p,xyz,root)
        m.update(metrics(p),frame=t)
        if last is not None:m['mid']=metrics((p+last)/2)['ear']
        last=p
        if t in [538,539.125,540,541,542,542.125,542.5,542.875,543,543.5,544.,545.]:
            ear=m['ear']
            print(t,*np.round([ear['lo'],ear['hi']],4),ear['over'],ear['under'],np.round(m['ear_mm'],2),m['contact_count'])
        out.append(m)
    return out


if __name__=='__main__':
    if '--new'in sys.argv:
        import lodgings
        seq=evaluate(lodgings.relax)
    else:seq=evaluate(relax)
    directory=BASE/'branch04'
    directory.mkdir(exist_ok=True)
    path=directory/('rigid.json' if '--new'in sys.argv else 'stretch.json')
    path.write_text(json.dumps(seq,indent=1))
