"""撮影の前に木取り、色・傷の数と境界、原寸比較用の原画を照合。"""
from compare import ROOT,OLD,BASE,Image,json,np,hashlib,measures,ROIS
def validate():
    ref=BASE/'assets/v6_retake_assets/reference/kit/craft.py'
    sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    assert sha(ref)=='f91fc92b2a365e4d200682f606d1c41963cdd860e387686ed4e5e20ec1d021cb'
    marks=json.loads((ROOT/'marks.json').read_text())
    assert all(-1.371<x<.511 and -1.371<u<.511 and .009<y<1.231 and .009<v<1.231 for x,y,u,v,w in marks)
    wood=np.asarray(Image.open(ROOT/'walnut.png'))
    assert wood.shape==(2790,4275,3)
    levels=np.percentile(wood,[0,5,50,95,100],axis=(0,1))/255
    desc=dict(files={k:sha(ROOT/k) for k in ('walnut.png','marks.json')},kit=sha(ref),
              roughness=levels[:,1].tolist(),cuts=sum(w>.00106 for x,y,u,v,w in marks),marks=len(marks),frames={})
    for f,rois in ROIS.items():
        p=OLD/f'frames/{f:04}.png'
        r=json.loads(p.with_suffix('.json').read_text())
        assert sha(p)==r['sha256'] and r['camera']['shutter_frames']==.5 and r['samples']==32
        img=Image.open(p).convert('RGB')
        assert img.size==(1280,720)
        desc['frames'][f]=dict(sha256=sha(p),seconds=r['seconds'],samples=r['samples'],areas={k:measures(img,v)for k,v in rois.items()})
    print(desc['roughness'],desc['cuts'])
    (ROOT/'survey'/'wood.json').write_text(json.dumps(desc,indent=2))
if __name__=='__main__':validate()
