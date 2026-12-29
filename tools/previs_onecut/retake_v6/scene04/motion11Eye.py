"""原画の虹彩模様をUV上で抽出。眼裂の局所系で色変位の逆像を求め、顔三角形で投影する。"""
from motion11Delta import read,ROOT,np,project,json
from PIL import Image
import hashlib,sys
folder=ROOT/'motion11'
topo=np.load(folder/'face.npz')
src=next((ROOT.parents[1]/'v3_retake_models').glob('char_von_braun_v40/*/tripo_rgb*jpg'))
im=np.asarray(Image.open(src))
assert im.shape[:2]==(8192,8192)
def smooth(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)
def smoother(x):
    t=np.clip(x,0,1)
    return t**3*(10-15*t+6*t*t)
def table(k,rows):
    records={}
    for u,deg,x0,y0,target in [(.564,18,.32,-.07,[-.315,.535]),(.6091,-20,.01,-.12,[-.103,.52])]:
        c,s=np.cos(np.deg2rad(deg)),np.sin(np.deg2rad(deg))
        transform=np.array([[.0072*c,.0072*s],[-.0036*s,.0036*c]])
        origin=[u,.837]
        uv=topo['uv']-origin
        valid=np.linalg.norm(uv,axis=2).max(1)<.012
        uv=uv[valid]
        tri=topo['tri'][valid]
        mats=np.concatenate((uv,np.ones((*uv.shape[:2],1))),axis=2)
        inv=np.linalg.pinv(mats)
        def world(xyz,query):
            vec=np.column_stack((query@transform,np.ones(len(query))))
            bary=np.einsum('ij,kjm->ikm',vec,inv)
            ids=bary.min(2).argmax(1)
            weights=bary[np.arange(len(query)),ids]
            assert weights.min()>-.00001
            return (xyz[tri[ids]]*weights[:,:,None]).sum(1)
        y,x=np.mgrid[-.31:.32:.012,-.18:.18:.012]
        samples=np.stack((x.ravel()+x0,y.ravel()+y0),1)
        atlas=(samples@transform+origin)*8192.
        rgb=im[8191-atlas[:,1].astype(int),atlas[:,0].astype(int)].astype(int)
        core=samples[(rgb[:,0]-rgb[:,2]<24)&(rgb[:,0]<142)]
        assert len(core)>120
        for f in (130,132,134,136,138,140,144,150):
            r=rows[f]['gaze']
            near=r.get('S04_Near',0.)
            delta=np.array([.00216*r['S04_GazeX'],.00162*r['S04_GazeY']])@np.linalg.inv(transform)
            def shift(x):
                d=np.linalg.norm(x,axis=1)[:,None]
                return (1.-near)*delta*(1.-smoother((d-.25)/.75))+near*np.array(target)*(1.-smooth(d/1.12))
            q=core.copy()
            for _ in range(65):q+=(core-q+shift(q))*.55
            err=np.abs(core-q+shift(q)).max()
            assert err<.0001
            xyz=np.load(ROOT/k/f'{int(32*f):07}.npz')['xyz']
            pts=world(xyz,np.vstack(([0.,0.],q)))
            pixels=project(pts,'regard')
            ctr=pixels[1:].mean(0)
            ref=pixels[0]
            # 旧版でのみ原画内に手前の虹彩が投影されるか色で照合。旧原画を合成には使わない。
            color={}
            if k=='motion10' and f in (130,134,138,144,150) and u==.564:
                photo=np.array(Image.open(ROOT/f'gesture07/regard/{f:04}.png')).astype(float)
                def sample_color(x):
                    d=photo[int(x[1])-2:int(x[1])+3,int(x[0])-2:int(x[0])+3,:3]
                    return d.mean((0,1)).round(2).tolist()
                color={'iris':sample_color(ctr),'sclera':sample_color(ctr+[17,1])}
            records.setdefault(f,{})['L' if u<.6 else 'R']=dict(eye_mm=(pts[0]*1000).tolist(),sample_count=len(q),
                iris_px=ctr.tolist(),offset_px=(ctr-ref).tolist(),local_radii=q.mean(0).tolist(),visible_fraction=float(np.mean(q[:,1]>2.8*r['S04_Lid']-1.6)),old_rgb=color)
    return records
if __name__=='__main__':
    result={k:table(k,read(k))for k in sys.argv[1:]}
    for k,d in result.items():
        for f,x in d.items():
            print(k,f,np.round(x['L']['offset_px'],2),np.round(x['R']['offset_px'],2),x['L']['visible_fraction'],x['L']['old_rgb'])
    result['sha256']=hashlib.sha256(src.read_bytes()).hexdigest()
    (ROOT/sys.argv[-1]/'iris.json').write_text(json.dumps(result,indent=2))
