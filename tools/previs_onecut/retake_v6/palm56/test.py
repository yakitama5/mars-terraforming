"""原画の書斎だけを組み、CPUで改修前後の評価済み位置と照明を照合。"""
from pathlib import Path
import sys,json,tempfile,hashlib
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parent/"bench29"),str(HERE.parent/'scene04'),str(HERE.parent/'drawing25')]
import assemblycheck as check,motion12Film,nail_bed,dimension,leader,vellum,instruments25,finish29
import numpy as np
from basis04 import dump,sha
from timing04 import source
from designer_source import BODY
OUT=check.OUT/"palm56"
OUT.mkdir(exist_ok=True)
import motion12Ready
motion12Ready.await_input()
old=check.night
def night(sh,folder):
    vellum.mount(sh)
    old(sh,folder)
check.night=night
class Done(Exception):pass
def start(sh):
    motion12Film.performance(sh)
    sc=sh.sc
    nail_bed.dress(sc)
    dimension.install(sc)
    leader.install(sh)
    instruments25.install(sh)
    finish29.install(sh)
    body=sc.objects[BODY]
    from knuckle40 import fingers
    from designer_source import RIG
    fingers.install(sh)
    rig=sc.objects[RIG]
    from knuckle40 import audit
    from palm56 import hand
    def at(f):
        sh.study.update(sh.office,max(36,source(f)))
        sc.frame_set(int(f),subframe=f-int(f))
        sh.office.update()
    def snapshot():
        result={}
        for ob in (rig,body,sc.objects[fingers.BAND],sc.objects[fingers.LEFT],
                   sc.objects['WS_Blueprint_Sheet'],*fingers.subjects(sc).values()):
            ev=ob.evaluated_get(sh.office.depsgraph)
            if ob==rig:
                data=np.array([np.array(b.matrix) for b in ev.pose.bones])
            else:
                data=fingers.read(ev.data,'position')
                if ob==body:
                    whole=data.copy()
                    data=data[fingers.read(ev.data,'K40 skin')<.01]
                elif ob==sc.objects[fingers.BAND]:
                    data=data[np.lexsort(data.T)]
            result[ob.name]=hashlib.sha256(data.tobytes()+np.array(ev.matrix_world).tobytes()).hexdigest()
        return result,whole
    sample=[120,307,110,138,156,175,190,230,270,290,307.5,325,350]
    before={}
    for f in sample:
        at(f)
        before[f]=snapshot()
    at(120)
    hand.install(sh)
    rows=[]
    for f in sample:
        at(f)
        row=fingers.measure(sh)
        if row['flips']:print('FLIPS',f,row['reversed'],flush=True)
        snap,new=snapshot()
        old,raw=before.pop(f)
        assert snap==old,[k for k in snap if snap[k]!=old[k]]
        m=body.evaluated_get(sh.office.depsgraph).data
        bend=fingers.read(m,'P56 bend')
        if f==120:print('MAPPING', {k:fingers.read(m,k)[6070] for k in ('NB joint','NB rest','K40 R fingers','Bench arm','P56 cover','K40 flesh')}, flush=True)
        d=np.linalg.norm(new-raw,axis=1)*1000.*body.matrix_world.to_scale().x
        local={}
        for key in ('P56 crest','P56 hollow','P56 pad','K40 L fingers','K40 R fingers'):
            use=fingers.read(m,key)>.35
            local[key]=[int(use.sum()),float(d[use].max()),np.round(np.percentile(bend[use],[10,50,90]),5).tolist()]
        print('TEST',f,local,row['max_mm'],flush=True)
        rows.append(dict(identity=snap,effect=local,measured=row))
    dump(OUT/'test.json',dict(code=sha(HERE/'hand.py'),rows=rows))
    for item in rows:audit.verify(item['measured'])
    raise Done()
check.performance=start
with tempfile.TemporaryDirectory(dir=OUT)as temp:
    folder=Path(temp)
    dump(folder/'motion08.json',dict())
    try:check.inspect(folder)
    except Done:print('VERIFIED installed',flush=True)
