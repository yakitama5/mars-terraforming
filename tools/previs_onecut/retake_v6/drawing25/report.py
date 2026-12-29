"""CPU照合と、追加撮影がある場合の原板不変項目の照合。retake_v6/py.sh で実行。"""
from pathlib import Path
import hashlib,json,sys,math
import numpy as np
from PIL import Image
BASE=Path(__file__).resolve().parents[2]
S=BASE/'assets/v6_retake_assets/scene04'
REF=S/'masterV6_01'
folder=S/'drawing25qa/test3'
def read(path):return json.loads(path.read_text())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
uv=read(folder/'map.json')
assert digest(Path(__file__).parent/'leader.py')==uv['code']
src=BASE/'assets/textures_v4/tex_saturn_v_blueprint_clean.png'
im=np.array(Image.open(src).convert('L'))
assert im.shape==(936,1664)
x,y=np.int32(np.floor(uv['tip']))
label=im[495:515,316:349]
def runs(mask):
    ids=np.flatnonzero(mask)
    return [[int(x.min()),int(x.max())] for x in np.split(ids,np.where(np.diff(ids)>1)[0]+1)if x.size]
assert im[y,x]<64
assert len(runs((label<128).any(0)))==3
series={int(k):v for k,v in read(folder/'projection.json').items()}
assert sorted(series)==list(range(17,469))
parts=['type','bar','stem','arrow']
counts=[24,16,66,12]
def intervals(fn):
    return runs([i in series and fn(series[i])for i in range(1+max(series))])
def complete(key):
    return lambda row:'open' in row[key]['count'] and len(row[key]['count'])==1
check={}
for key,n in zip(parts,counts):
    assert all(sum(v[key]['count'].values())==n for v in series.values())
    check[key]=dict(partial_or_full=intervals(lambda r:'open'in r[key]['count']),full=intervals(complete(key)))
check['all']=intervals(lambda r:all(complete(k)(r) for k in parts))
check['finished']=intervals(lambda r:all(complete(k)(r) for k in parts) and r['mark']['millimetres']>158.19 and r['mark']['opacity']==1.)
reference={f:read(REF/'frames'/f'{f:04}.json')for f in range(17,547)}
for f,v in series.items():
    for k in ('opacity','millimetres'):
        assert abs(reference[f]['graphite'][k]-v['mark'][k])<.00001,(f,k)
assert all(reference[f]['graphite']['opacity']==0. for f in range(469,547))
result=dict(sha=digest(src),uv=uv,label_ink_columns=runs((label<128).any(0)),tip_luma=int(im[y,x]),
            available=check,clock_verified=len(series),tip_error_mm=max(v['mark'].get('tip_error_mm',0.)for v in series.values()),
            stroke_mm=math.dist(uv['start'],uv['end'])/1.664,
            ink_fades=intervals(lambda r:r['mark']['opacity']<1.))
print(json.dumps(result,ensure_ascii=False,indent=1))
(folder/'report.json').write_text(json.dumps(result,indent=2))
if len(sys.argv)>1:
    name=sys.argv[1]
    assert name.isidentifier()
    take=S/name
    records={}
    for p in sorted((take/'frames').glob('*.json')):
        f=int(p.stem)
        new,old=read(p),reference[f]
        assert digest(p.with_suffix('.png'))==new['sha256']
        assert new['recipe']==digest(take/'recipe.json')
        keys=['graphite','camera','settings','assembly_clock','lights']
        for k in keys:assert old.get(k)==new.get(k),(f,k)
        records[f]=new['sha256']
    print('VERIFIED',len(records))
    (folder/(name+'.json')).write_text(json.dumps(records,indent=2))
