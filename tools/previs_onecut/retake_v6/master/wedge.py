"""ネガ選定と光学処理を混同しないため、同じ原画の使用前・使用後を残す。"""
from timeline import *
from finder import contact
from stock import finish,kit,LIGHT
import numpy as np

def plate_pair(target,s,f,path,title):
    before=get(path)
    report=dict(s=s,f=f,path=path,hash=sha(path))
    if path.is_relative_to(OUT/f'scene{s:02}')and film.opacity(emulsion(s,f))>0:
        assert s in (5,6,7)
        report['emulsion']=emulsion(s,f)
        before=film.develop(before,emulsion(s,f))
    actor=None
    if s==4 and f<=248 and path.is_relative_to(OUT/'scene04'):
        matte=path.parent.parent/'mattes'/f'{f:04}.npz'
        if matte.exists():
            from negative import foreground
            actor=foreground(path,f)
            report['actor']=sha(matte)
    after=finish(before,s,f,report,actor)
    for name,a in [('raw',before),('grade',after)]:
        assert cv2.imwrite(str(target/(title+'-'+name+'.png')),a)
    return report

def guide(name,frames):
    target=OUT/'master_tests'/name
    target.mkdir(parents=True,exist_ok=True)
    assert len(set((s,f)for s,f,_ in frames))==len(frames)
    pairlist=[]
    trials=[]
    for s,f,path in frames:
        code=f'{s:02}-{f:04}'
        report=plate_pair(target,s,f,path,code)
        trials.append(report)
        pairlist.extend([(f'{code}   {name}',target/(code+'-'+name+'.png'))for name in ['raw','grade']])
        print('TEST',code,round(report['mae'],2),report['check']['detail_kept'],report['peak'],flush=True)
    contact(target/'pairs.jpg',pairlist,4,390)
    dump(target/'wedge.json',trials)

if __name__=='__main__':
    curve=kit.to8(kit.display(LIGHT[:,None,None].repeat(3,2),kit.VIEW))
    assert np.array_equal(curve[:,0,0],np.arange(256))
    if sys.argv[1]=='pilot':
        guide('pilot01',[(s,f,old(s,f))for s,f in [(1,83),(1,345),(2,158),(2,451),(2,643),(3,36),
              (3,175),(3,260),(4,120),(4,230),(5,102),(5,222),(6,94),(6,188),(7,184),(7,483)]])
    else:
        setting=read(Path(sys.argv[2]))
        guide(sys.argv[1],[(s,f,BASE/path)for s,f,path in setting])
