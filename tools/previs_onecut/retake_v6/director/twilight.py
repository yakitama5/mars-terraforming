"""夕景で明暗が逆転した地表を追う。目視で合わせた樹冠の高さを中間コマへ補間。"""
import sys
from pathlib import Path
from prepare import HOME, read, get, dump, sha
from rebounds import detect_rebounds
import numpy as np

def inspect(version):
    assert version.startswith('dusk') and version.isidentifier()
    path=HOME/version
    doc=read(path/'light.json')
    rows=[r for r in doc['captures'] if 1103<=r['G']<=1115]
    gs=[r['G'] for r in rows]
    assert set(gs)>={1103,1108,1112,1115}
    offsets=np.rint(np.interp(gs,[1103,1108,1112,1115],[125,163,208,241])).astype(int)
    spans=[(600,690),(690,870),(870,960)]
    results={}
    for key in ('before','after'):
        values=[]
        for g,y,r in zip(gs,offsets,rows):
            p=path/key/f'{g:04}.png'
            assert sha(p)==r['source' if key=='after' else 'original']
            pixel=get(p)[y:y+30].astype('f')
            luma=pixel@np.array([.0722,.7152,.2126],'f')
            values.append([round(float(np.median(luma[:,l:h])),3) for l,h in spans])
        # 抜粋の4枚は補間しない。実際の差も出し、3点中央値で隠れる戻りを目視する。
        adjacent=np.diff(values,axis=0).max(axis=0)
        checks=detect_rebounds(values)
        for d in checks:d.update(first=gs[d['start']],last=gs[d['end']])
        results[key]=dict(levels=values,positive_step=adjacent.tolist(),peaks=checks)
        print(key,gs, [round(v[1],1) for v in values], np.round(adjacent,1).tolist(),flush=True)
    dump(path/'twilight.json',dict(exposures=sha(path/'light.json'),frames=gs,rows=offsets.tolist(),spans=spans,
                  measurements=results,script=sha(Path(__file__)),filter=sha(Path(__file__).with_name('rebounds.py'))))

if __name__=='__main__':inspect(sys.argv[1])
