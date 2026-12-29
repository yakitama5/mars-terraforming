"""独立合格後、静止と前作の承認物を読み直す。"""
from base06 import *
STILL=HOME/'still01'
P5=LAST5.parent/'preview02'
def confirm(folder):
    approved=read(SRC6/'review.json')['stills'][-1]
    assert approved['verdict']=='PASS'and approved['cuts']==['PASS']*3 and approved['take']==STILL.name
    v=STILL/'qa/validation.json'
    assert sha(v)==approved['validation_sha256']
    report=read(v)
    verified={}
    for k,r in [('files',HOME),('sources',BASE),('inputs',BASE)]:
        for p,h in report[k].items():
            assert sha(r/p)==h,p
            verified[h]=version(r/p)
    for p in [SRC6/'still01.md',SRC6/'design.md',HOME/'input.json',LAST5/'handoff.json',v,HOME/'references/AS11-40-5878.jpg']:
        verified[sha(p)]=version(p)
    refs={k:verified.get(v) for k,v in approved.items()if k.endswith('_sha256')}
    assert all(refs.values()),[k for k,v in refs.items()if not v]
    r=read(SRC6.parent/'scene05/review.json')['previews'][-1]
    movie=P5/'scene05_480p30_preview02.mp4'
    assert r['verdict']=='PASS'and sha(movie)in r.values()
    folder.mkdir(exist_ok=True)
    seal(folder/'approval.json',dict(still=approved,links=refs,previous=r,movie=sha(movie)))
    print('VERIFIED',len(refs),len(verified),movie.name)
if __name__=='__main__':confirm(HOME/sys.argv[1])
