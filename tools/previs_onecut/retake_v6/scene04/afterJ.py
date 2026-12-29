"""同じカメラの未加工PNGから照明の対照を計測。画像や既存テイクには書き込まない。"""
from pathlib import Path
import sys,hashlib,json
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene04'
ROI={'lamp':(120,dict(arrow=(378,142,411,177),lip=(728,226,748,246),band=(544,204,583,217),
                     right=(1080,245,1145,300),transmit=(427,83,567,143),stem=(315,641,370,702),
                     ferrule=(345,267,468,310))),
     'frames':(325,dict(rim=(12,214,19,240)))}

def exposure(img,box):
    x,y,u,v=box
    p=img[y:v,x:u]
    luma=p@[.2126,.7152,.0722]
    unit=p/255.
    linear=np.where(unit<.04045,unit/12.92,((unit+.055)/1.055)**2.4)@[.2126,.7152,.0722]
    return dict(box=box,linear=float(linear.mean()),white248=int((p.min(2)>=248.).sum()),luma=float(luma.mean()/255.),
                max=float(luma.max()/255.),rgb=p.mean((0,1)).tolist(),d2=float(np.abs(np.diff(luma,n=2,axis=0)).mean()))
def measure(take):
    root=ROOT/take
    result={}
    for key,(f,rect) in ROI.items():
        path=root/key/f'{f:04}.png'
        info=json.loads(path.with_suffix('.json').read_text())
        ref=json.loads((ROOT/'night10'/key/f'{f:04}.json').read_text())
        assert info['sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
        assert info['level']==6 and info['settings']==ref['settings']
        assert info.get('macro')==ref.get('macro')
        if key=='frames':
            assert info['camera']==ref['camera']
        p=np.asarray(Image.open(path).convert('RGB'),float)
        assert p.shape==(720,1280,3)
        result[key]=dict(sha256=info['sha256'],regions={k:exposure(p,v)for k,v in rect.items()})
    light=info['lights']
    result['strip']=light['Window strip']
    return result
if __name__=='__main__':
    names=sys.argv[1:]
    assert len(names) in (0,3)
    data={k:measure(k)for k in ['night10','stripoff','milkoff',*names]}
    for name,m in data.items():
        print(name,*(f"{key} {r['linear']:.4f}/{r['white248']}" for group in ROI for key,r in m[group]['regions'].items()))
    for a,b,c in [('night10','stripoff','milkoff')]+([names]if names else []):
        assert data[a]['strip']>0 and not data[b]['strip'] and data[c]['strip']==data[a]['strip']
    file=ROOT/'fit56'/('afterJ.json'if names else 'beforeJ.json')
    file.write_text(json.dumps(data,indent=2))
