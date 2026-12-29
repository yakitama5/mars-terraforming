"""I07cの本編画角・拡大の比較。旧画角のsideはmacro欄の実カメラでも一致を確認する。"""
import sys
from compare import ROOT,np,json,compare
from inspect_trace import track
main='frames:120,230,270,290,307,312,315,318,325,350'
detail='side:307,312,315,318,325;cuff:307,325,350;trace:290,307,325'
revision='frames:120,230,270,290,307,312,325,350;side:325;cuff:307,325,350;trace:290,307,325'

def verify(take,previous):
    compare(previous,take,main)
    compare(previous,take,detail,'details-')
    compare('gesture02',take,revision,'revision-')
    track(previous,take)
    audit={}
    for f in (307,312,315,318,325):
        def lens(key):
            doc=json.loads((ROOT/key/'side'/f'{f:04}.json').read_text())
            return doc['macro']
        for other in ([previous,'gesture02']if f==325 else[previous]):
            a,b=lens(take),lens(other)
            va,vb=[np.subtract(k['local'],k['target'])for k in (a,b)]
            assert a['lens']==b['lens'] and np.allclose(va,vb,atol=.00001)
            audit[f'{f}/{other}']=dict(lens=a['lens'],delta_vector_mm=(1000*(va-vb)).tolist(),
                followed_shift_mm=(1000*np.subtract(a['target'],b['target'])).tolist())
    (ROOT/take/'macro.json').write_text(json.dumps(audit,indent=2))
if __name__=='__main__':
    if sys.argv[1]=='spec':print(main+';'+detail)
    else:verify(*sys.argv[1:])
