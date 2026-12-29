"""審査済み静止と物理計算を読み取り専用で起動前照合。"""
from base05 import *
STILL=HERE/'still01'
MEASURE=HERE/'motion02'
LAB=HERE/'layer01'
def verify(take):
    record=read(SRC/'review.json')['stills'][-1]
    assert record['verdict']=='PASS'and record['state']=='COMPLETE'and record['take']=='still01'
    assert record['cuts']==['PASS']*4 and not record['required_fixes']
    expected={k:v for k,v in record.items()if k.endswith('_sha256')}
    paths={}
    for folder in [MEASURE,STILL,LAB]:
        for f in (*folder.glob('*.json'),*(folder/'qa').glob('*.json')):
            paths[sha(f)]=str(f.relative_to(BASE))
    for f in (SRC/'still01.md',SRC/'design.md',LAST/'handoff.json',HERE/'input.json'):
        paths[sha(f)]=str(f.relative_to(BASE))
    assert set(expected.values())<=paths.keys(),[k for k,v in expected.items()if v not in paths]
    for p,v in read(STILL/'qa/references.json').items():assert sha(BASE/p)==v,p
    for folder in (STILL,LAB):
        for p,v in read(folder/'qa/manifest.json').items():assert sha(folder/p)==v,p
        data=read(folder/'qa/capture.json')
        for p,v in data['logs'].items():assert sha(folder/p)==v,p
        for p,v in data['files'].items():
            item=folder/p
            assert sha(item)==v['sha256'] and sha(item.with_suffix('.json'))==v['json']
            if folder==LAB:assert sha(item.with_suffix('.npz'))==read(item.with_suffix('.json'))['linear']['npz']
    print('VERIFIED approved references and captures',flush=True)
    x=read(HERE/'input.json')
    assert sha(LAND)==x['land']
    for p,v in {**x['sources'],**x['files']}.items():assert sha(BASE/p)==v,p
    for r in x['volumes']:
        p=BASE/r['path']
        assert sha(p)==r['record']['sha256'] and sha(p.with_suffix('.json'))==r['meta_sha']
    locked=dict(approval=record,keys={k:paths[v]for k,v in expected.items()},files=len(x['files']),volumes=len(x['volumes']),
         summary=sha(STILL/'qa/capture.json'),land=sha(LAND),scripts={n:sha(SRC/n) for n in ('approve05.py','reel05.py')})
    take.mkdir(exist_ok=True)
    seal(take/'approved.json',locked)
    print('VERIFIED',take.name,locked['files'],locked['volumes'],flush=True)
if __name__=='__main__':verify(HERE/sys.argv[1])

