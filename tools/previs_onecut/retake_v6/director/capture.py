"""本番装置で撮った再試写の現像と照合。監督用の比較と、上映版に使うコマを分ける。"""
from prepare import *
from functools import lru_cache
from device_log import collect
from collections import defaultdict
import re

GROUPS=dict(SELECT,
    silver=(1,{80,83,87,90,95,99,102,106,110,115,120,127,136,140,155,166,180,197,211,228,240,252,254}),
    bench=(4,SELECT['drawing'][1]|{80,110,138,156,175,190,290}),
    walk=(6,{6,72,88,103,110,124,134,155,171,182,200,212,226,239,256,290,312,332,345,359,360}),
    visor=(7,{1,4,8,15,22,30,37,45,50,56,59,62,67,75,80,89,94,105,110,120,127,132}),
    aurora=(7,{271,274,279,283,285,291,296,307,320,331,345,361,373,389,405,424,445,462,476,489,510,530,545,550,559}))
GROUPS['inside'][1].update({578,579,639,655,675,676,685,687,688,689,690,694,700,706})

def equipment(folder,s,frames):
    paths=[p for p in folder.glob('*.log') if any(
        a.startswith('SHOT ')for a in p.read_text(errors='replace').splitlines())]
    assert paths and len(paths)==1,paths
    log=paths[0]
    if log.name==metal.TOOLS.get(s,'-')+'.log' and s!=4:
        return metal.inspect(folder,s,frames)
    groups=defaultdict(list)
    index=[]
    def lines():
        for n,line in enumerate(log.read_text(errors='replace').splitlines(),1):
            if line.startswith('SHOT '):
                _,kind,f,t=line.split()
                assert kind.isidentifier() and np.isfinite(float(t)) and int(f)>0
                index.append((kind,int(f)))
                groups[kind].append(int(f))
                yield 'SHOT '+f+' '+t
            else:yield line
    rows=list(lines())
    assert list(frames)==groups['frames'] and len({*index})==len(index)
    # 同じコマを異なるカメラで撮る場合は、各露光が終わるまでの区間を検査する。
    result=[]
    i=0
    for n,raw in enumerate(rows):
        if not raw.startswith('SHOT '):continue
        kind,f=index[len(result)]
        entry,=collect(rows[i:n+1],[f],'Apple M5 Pro')
        entry['lines']=[l+i for l in entry['lines']]
        i=n+1
        file=folder/f'{kind}/{f:04}.json'
        r=read(file)
        assert abs(entry['seconds']-r['seconds'])<.00051 and sha(file.with_suffix('.png'))==r['sha256']
        entry.update(group=kind,receipt=sha(file),hash=r['sha256'])
        result.append(entry)
    assert len(result)==len(index)
    return dict(log=sha(log),folder=folder,scene=s,groups=groups,measured=result,
                seconds=sum(r['seconds']for r in result))

@lru_cache(maxsize=None)
def silver(folder):
    cfg=folder/'settings.json'
    recipe=folder/'recipe.json'
    c,r=read(cfg),read(recipe)
    assert c['blender']=='5.3.1'and c['device']=='GPU'and c['oidn_gpu'] and c['denoiser']=='OPENIMAGEDENOISE'
    assert (c['shutter'],c['position'],c['fps'],c['samples'])==(.5,'CENTER',30,32)
    assert c['resolution']==[1280,720] and not c['preview']
    prev=BASE/'assets/v4_retake_assets/scene01/final01'
    assert c['original']==sha(prev/'settings.json')
    assert r['settings']==sha(cfg)
    assert all(sha(BASE/p)==v for p,v in r['scripts'].items())
    for file in ['camera.json','end_state.json']:
        assert sha(folder/file)==sha(prev/file)
    return dict(settings=sha(cfg),recipe=sha(recipe),camera=c['camera'])

def develop(s,f,folder,frames):
    if s==1:
        p=folder/f'frames/{f:04}.png'
        r=read(p.with_suffix('.json'))
        check=silver(folder)
        assert r['frame']==r['G']==f and sha(p)==r['sha256'] and r['samples']==32 and r['motion_blur']
        assert r['settings']==check['settings']and r['recipe']==check['recipe']
        raw,more=get(p),dict(input=p,rendered=True,input_hash=r['sha256'],receipt=sha(p.with_suffix('.json')),
                samples=32,seconds=r['seconds'],**check)
    else:
        raw,more=negative.select_plate(s,f,{s:(folder,frames[0],frames[-1])},False)
    actor=negative.foreground(more['input'],f) if s==4 and f<=248 else None
    assert more['rendered']
    return stock.finish(raw,s,f,actor=actor),more

def screen(kind,take,version,base='C'):
    s,picks=GROUPS[kind]
    assert take.isidentifier() and version.isidentifier() and base.isidentifier()
    out=HOME/version
    make(out)
    folder=(OUT/'cladding32' if s==1 else OUT/f'scene{s:02}')/take
    frames=sorted(int(p.stem)for p in (folder/'frames').glob('*.json'))
    assert frames and frames==sorted(int(p.stem)for p in (folder/'frames').glob('*.png'))
    hardware=equipment(folder,s,frames)
    previous={} if base=='C' else {r['frame']:r for r in read(HOME/base/'light.json')['captures']}
    def measure(f):
        g=number(s,f)
        stem=f'{g:04}.png'
        old=read(FIRST/f'log/{g:04}.json')
        first=FIRST/'plates'/stem
        assert old['scene']==s and old['frame']==f and old['source']==sha(first)
        if f in previous:
            first=HOME/base/'after'/stem
            assert sha(first)==previous[f]['source']
        original=sha(first)
        before,after=[out/side/stem for side in ('before','after')]
        link(first,before)
        a=get(before)
        b,more=develop(s,f,folder,frames)
        assert a.shape==b.shape==(720,1280,3)
        write(after,b)
        diff=cv2.absdiff(a,b)
        rec=dict(frame=f,scene=s,G=g,original=original,source=sha(after),first=sha(FIRST/f'log/{g:04}.json'),
             compare=base if f in previous else 'C',negative=more['input'],exposure=more,mean_change=float(diff.mean()),
             max_change=int(diff.max()))
        return rec,pair(out,a,b,rec,f) if f in picks or len(frames)<50 else None
    with ThreadPoolExecutor(3) as pool:x=list(pool.map(measure,frames))
    record(out,[r for r,j in x],[j for r,j in x if j],scene=s,take=take,base=base,hardware=hardware,
           code=sha(Path(__file__)),core=sha(SRC/'director/prepare.py'))

if __name__=='__main__':screen(*sys.argv[1:])
