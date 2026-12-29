"""撮影順・再起動・明暗差と線形パスの検査。元の失敗例と再構築後を区別。"""
from light_report import PATCHES
from replay import *
from score import capture
from linear import layers
import functools

BASE=OUT/'rebuild'
@functools.lru_cache(maxsize=4)
def masks(f):
    parts={}
    def box(x,y,u,v):
        a=np.zeros((720,1280),bool)
        a[y:v,x:u]=True
        return a
    parts['full']=box(0,0,1280,720)
    if f not in (341,694):return parts
    for tag,rect in PATCHES.items():parts[tag]=box(*rect)
    folder=BASE/'base_a'
    ids=layers(sorted(folder.glob(f'take*/{f:04}.exr'))[0])['ViewLayer.Object Index.X']
    labels=read(folder/'indices.json')
    def select(*prefix):
        return np.isin(ids,[int(k) for k,n in labels.items()if n.startswith(prefix)])
    def inside(a):
        b=a.copy()
        for i in (-1,1):
            for d in (0,1):b &=np.roll(a,i,d)
        return b
    if f==341:
        parts['grass']=box(0,542,1280,720)
        parts['rock']=box(289,354,718,438)
        parts['stalks']=inside(select('Golden feather','Burred red','Old straw','Wet-hollow','Steppe ','Low grazed'))
        parts['walls']=inside(select('Western skyline','First eroded','Central •','West •','Western saddle'))
    if f==694:
        b=inside(select('tripo_node_01a23564-4e00'))
        parts['arm']=b&box(466,234,542,333)
        parts['coat']=b&box(420,319,550,443)
        parts['spear']=select('tripo_node_01a28d7b.001')
        parts['hair']=select('Wool undercoat','Mammoth • weighted')
        parts['skin']=inside(select('tripo_node_01a23f2f'))
        parts['dust']=box(72,548,250,648)
    assert all(m.any()for m in parts.values())
    return parts

def load(p):
    return np.asarray(Image.open(p).convert('RGB'),np.float32)

def stats(a):
    return dict(mean=float(a.mean()),signed=float(a.mean()),mae=float(abs(a).mean()),
        p95=float(np.quantile(abs(a),.95)),peak=float(abs(a).max()))

def matrix(a,b,frame):
    x,y=map(load,(a,b))
    diff=luma(x)-luma(y)
    result={}
    for k,m in masks(frame).items():
        rec=stats(diff[m])
        rec.update(count=int(m.sum()),rgb_a=x[m].mean(0).tolist(),rgb_b=y[m].mean(0).tolist(),
                   pass_metric=rec['mae']<=(.1 if k=='full' else .5)and rec['p95']<=2.)
        result[k]=rec
    out=dict(a=str(a.relative_to(OUT)),b=str(b.relative_to(OUT)),frame=frame,
         display=result,accepted=all(item['pass_metric']for item in result.values()),
         tile_abs=float(abs(diff.reshape(18,40,32,40).mean((1,3))).mean()))
    if all(p.with_suffix('.exr').exists()for p in (a,b)):
        exa,exb=(layers(p.with_suffix('.exr'))for p in (a,b))
        out['index_delta']=int(np.count_nonzero(exa['ViewLayer.Object Index.X']!=exb['ViewLayer.Object Index.X']))
        key='ViewLayer.Noisy Image.'
        def linear(d):return .2126*d[key+'R']+.7152*d[key+'G']+.0722*d[key+'B']
        noise=linear(exa)-linear(exb)
        out['linear']={k:stats(noise[m])for k,m in masks(frame).items()}
    return out

def gather(mode):
    folders=sorted(BASE.glob(mode+'_*'))
    captures={}
    paths={}
    checks=[]
    assert folders
    for folder in folders:
        records=capture(folder)
        captures[folder.name]=records
        for rec in records['frames']:
            f,group=rec['frame'],rec['group']
            p=folder/group/f'{f:04}.png'
            for ext in ('.before.json','.after.json','.exr'):
                src=p.with_suffix(ext)
                if src.exists():rec[ext]=digest(src)
            if f in paths:checks.append(matrix(paths[f],p,f))
            else:paths[f]=p
    return dict(captures=captures,checks=checks)

def table(mode):
    data=gather(mode)
    save(BASE/(mode+'.json'),data)
    for r in data['checks']:
        s=r['display']
        print(r['b'],r['accepted'],*(round(s[k]['mae'],3) for k in ('full','B','animal') if k in s),round(r['tile_abs'],3),flush=True)

if __name__=='__main__':
    for mode in sys.argv[1:]:table(mode)
