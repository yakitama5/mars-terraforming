"""Gate A用。現像の比較では同じ入力、前作の比較では同じ動作に合わせる。"""
from timeline import *
from wedge import guide
from finder import contact
import numpy as np

NEEDED={
    1:[83,198,299,345,360],
    2:[1,36,108,370,371,421,451,498,536,541,542,543,544,545,600,639,655,685,687,688,690,705,706],
    3:[5,106,126,175,213,260,300],
    4:[1,120,136,137,138,150,165,230,270,290,307,311,315,318,325,350],
    5:[111,345,355,405,478,597,656,689,705,725,736],
    6:[94,128,183,360],
    7:[1,94,115,116,156,179,184,190,197,204,208,212,219,232,304,489,530,555]
}

def former(s,f):
    if s!=5:return f
    return round(np.interp(f,[1,144,345,405,725,747],[1,144,152,212,241,263]))

def collect(name,takes):
    new={int(k):v.split('+')for k,v in zip([2,4,5,6,7],takes,strict=True)}
    edits=read(HERE/'shots.json')
    inputs=[]
    for s,frames in NEEDED.items():
        a,b=edits.get(str(s),dict(range=[0,0]))['range']
        for f in frames:
            if a<=f<=b:
                options=[OUT/f'scene{s:02}'/tag/'frames'/f'{f:04}.png'for tag in new[s]]
                source=next((p for p in options if p.is_file()),None)
                assert source is not None, options
                receipt=read(source.with_suffix('.json'))
                assert sha(source)==receipt['sha256']
                if s==4 and f<=248:assert 'foreground'in receipt
            else:source=old(s,f)
            assert get(source).shape==(720,1280,3)
            inputs.append([s,f,source])
    out=OUT/'master_tests'/name
    out.mkdir(parents=True,exist_ok=True)
    assert not (out/'selection.json').exists(),out
    dump(out/'selection.json',inputs)
    guide(name,inputs)
    comparisons=[]
    checks=read(out/'wedge.json')
    for s in NEEDED:
        before_after=[]
        for k in checks:
            if k['s']!=s:continue
            f=k['f']
            ref=former(s,f)
            a=old(s,ref)
            stem=f'{s:02}-{f:04}'
            raw=out/(stem+'-raw.png')
            b=out/(stem+'-grade.png')
            before_after.extend([(f'v5  S{s}  F{ref}',a),(f'v6  S{s}  F{f}',b)])
            comparisons.append(dict(frame=frame_clock(s,f),previous_frame=ref,
                original=a,raw=raw,graded=b,sha=[sha(p)for p in (a,raw,b)]))
        for page,offset in enumerate(range(0,len(before_after),12),1):
            contact(out/f'v5-{s:02}-{page}.jpg',before_after[offset:offset+12],2,544)
    dump(out/'proof.json',comparisons)
    print('VERIFIED',name,len(comparisons))
if __name__=='__main__':collect(sys.argv[1],sys.argv[2:])
