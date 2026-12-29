"""監督試写の再撮影。第一ネガをそのまま保管し、各変更を仕上げ後の同一画角で比較する。"""
from pathlib import Path
import sys,os
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'master'))
from timeline import *
import numpy as np
import negative,metal,stock
from rounds import lensfilm,nanokit
from gates import book

FIRST=book('C',1)
HOME=OUT/'director'
SELECT={
'spray':(5,set()),
'breeze':(2,{397,399,401,413,425,437,440,448,461,470,*range(472,499,2),501,510,522,524,531,541,542,543,545,550,556}),
'inside':(2,{579,585,598,610,622,632,639,640,646,650,655,660,666,669,673,675,676,679,682,*range(684,693),695,699,703,706,710,715,719,721}),
'moon':(3,{97,103,106,109,113,117,121,124,131,141,147,153,160,169,177,186,195,202,210,222,233,244,255,260,264,270,277}),
'drawing':(4,{17,38,74,81,94,107,120,139,162,181,196,213,230,240,247,251,259,262,270,278,286,290,295,300,307,315,320,325,327,330,335,350,362,365,370,383,400,410,420,423,424,430,437,445,452,461,469})
}

def write(path,a):
    if path.exists():assert np.array_equal(get(path),a),path
    else:assert cv2.imwrite(str(path),a,[cv2.IMWRITE_PNG_COMPRESSION,2])

def link(path,target):
    if target.exists():assert sha(target)==sha(path)
    else:os.link(path,target)

def pair(out,a,b,rec,frame):
    file=out/f'pairs/{frame:04}.png'
    write(file,cv2.hconcat((a,b)))
    return dict(frame=frame,pair=file,sha=sha(file),original=rec['original'],source=rec['source'],
                compare=lensfilm.compare(a[:,:,::-1],b[:,:,::-1]))

def make(out):
    for p in ('before','after','pairs'):(out/p).mkdir(exist_ok=True,parents=True)
    assert not (out/'compare.json').exists(),out

def record(out,captures,obs,**info):
    dump(out/'light.json',dict(**info,captures=captures))
    dump(out/'compare.json',dict(kit=nanokit.PIN,proof=sha(out/'light.json'),observations=obs))
    print(out.name,len(captures),'frames',len(obs),'pairs',flush=True)

def prepare(kind,take,version):
    scene,picks=SELECT[kind]
    assert take.isidentifier() and version.startswith(kind) and version.isidentifier()
    out=HOME/version
    make(out)
    info=dict(scene=scene,take=take,code=sha(Path(__file__)))
    if scene==3:
        folder=OUT/take
        result=read(folder/'exposures.json')
        assert result['code']==sha(SRC/take/'anchor.py')
        info['witness']=sha(folder/'exposures.json')
        receipts={r['f']:r for r in result['frames']}
        frames=sorted(receipts)
        assert frames==list(range(32 if take not in ('moon24','moon24b') else 97,278))
        if take not in ('moon24','moon24b'):picks=picks|{32,44,53,69,74,83,91}
    else:
        folder=OUT/f'scene{scene:02}'/take
        frames=sorted(int(p.stem)for p in (folder/'frames').glob('*.json'))
        assert len(frames)>0 and frames==sorted(int(p.stem)for p in (folder/'frames').glob('*.png'))
        info['hardware']=metal.inspect(folder,scene,frames)
    def measure(f):
        g=number(scene,f)
        stem=f'{g:04}.png'
        first=FIRST/'plates'/stem
        old=read(FIRST/f'log/{g:04}.json')
        assert sha(first)==old['source'] and old['scene']==scene and old['frame']==f
        before=out/'before'/stem
        after=out/'after'/stem
        link(first,before)
        a=get(first)
        if scene==3:
            row=receipts[f]
            orig=folder/'plates'/stem
            assert row['G']==g and sha(orig)==row['output'] and old['source']==row['original']
            link(orig,after)
            b=get(after)
            extra=dict(angular_registration=row)
        else:
            raw,more=negative.select_plate(scene,f,{scene:(folder,frames[0],frames[-1])},False)
            orig=more['input']
            actor=negative.foreground(orig,f) if scene==4 and f<=248 else None
            b=stock.finish(raw,scene,f,actor=actor)
            write(after,b)
            extra=dict(exposure=more)
        assert a.shape==b.shape==(720,1280,3)
        diff=cv2.absdiff(a,b)
        rec=dict(frame=f,scene=scene,G=g,original=old['source'],source=sha(after),
             first=sha(FIRST/f'log/{g:04}.json'),negative=orig,mean_change=float(diff.mean()),
             max_change=int(diff.max()),**extra)
        return rec,pair(out,a,b,rec,f) if f in picks or len(frames)<40 else None
    with ThreadPoolExecutor(3) as pool:results=list(pool.map(measure,frames))
    record(out,[x for x,y in results],[y for x,y in results if y],**info)

if __name__=='__main__':prepare(*sys.argv[1:])
