"""左手の指先を検査する視線を右腕が遮るか、人体表面への光線で測定する。"""
from motion12Check import *
def test(xyz,tri,eye):
    pts=xyz[tri[np.char.startswith(tags,'R_')[tri].any(1)]].astype('d')
    a=pts[:,0];b=pts[:,1]-a;c=pts[:,2]-a
    diff=eye-a
    r=np.cross(diff,b)
    det=(r*c).sum(1)
    def clear(end):
        d=end-eye
        h=np.cross(d,c)
        denom=(h*b).sum(1)
        ok=np.abs(denom)>1e-13
        den=np.where(ok,denom,1.)
        u=(diff*h).sum(1)/den
        v=(r@d)/den
        t=det/den
        return not np.any(ok&(u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<=1))
    result={}
    for tag in ('L_Index3','L_Mid3','L_Thumb3'):
        p=xyz[tags==tag]
        pts=p[np.linspace(0,len(p)-1,32,dtype=int)]
        result[tag]=sum(clear(x)for x in pts)
    return result
if __name__=='__main__':
    output={}
    for f in (270,315,325):
        path=ROOT/f'motion12/{f*32:07}.npz'
        if not path.exists():continue
        data=np.load(path)
        for eye in ((.30,.580,.913),(.164,.435,.993))if f==270 else ((.30,.580,.913),):
            info=test(data['xyz'],data['tri'],np.array(eye))
            output[f'{f}_{eye}']=info
            print(f,eye,info)
    (ROOT/'motion12/anchor.json').write_text(json.dumps(output,indent=2))
