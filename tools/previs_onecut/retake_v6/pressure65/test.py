"""原画の書斎だけを組み、CPUで改修前後の評価済み位置と照明を照合。"""
from pathlib import Path
import sys,tempfile
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parent/"bench29"),str(HERE.parent/'scene04'),str(HERE.parent/'drawing25')]
import assemblycheck as check,motion12Film,nail_bed,dimension,leader,vellum,instruments25,finish29
import numpy as np
from basis04 import dump,sha
from timing04 import source
from designer_source import BODY
OUT=check.OUT/"pressure65"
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
    fingers.install(sh)
    from knuckle40 import audit
    from palm56 import hand
    def at(f):
        sh.study.update(sh.office,max(36,source(f)))
        sc.frame_set(int(f),subframe=f-int(f))
        sh.office.update()
    hand.install(sh)
    from thought64 import gesture
    gesture.install(sh)
    from pressure65 import load
    import frame04
    from desk_check import coords,faces
    names=[g.name for g in body.vertex_groups]
    mesh=body.data
    tags=np.array([names[max(v.groups,key=lambda w:w.weight).group] if v.groups else '' for v in mesh.vertices])
    for name in ['Index','Mid','Ring','Pinky','Thumb']:
        mesh.attributes.new('Finger'+name,'FLOAT','POINT').data.foreach_set('value', np.char.startswith(tags,'L_'+name).astype('f'))
    import inspect_pad
    sample=[120,159.75,160,190,230,239,245,251,260,267,270,280,290,302,307,307.5,309,310,311,312,313,315,318,325,330,331,340,350]
    def xyz(ob):
        ev=ob.evaluated_get(sh.office.depsgraph)
        return 1000.*(coords(ev.data,ev.matrix_world)-np.array(frame04.LOCATION))@np.asarray(frame04.ROTATION.to_matrix())
    baseline={}
    for f in sample:
        at(f)
        baseline[f]=xyz(body)
    at(120)
    load.install(sh)
    rows=[]
    for f in sample:
        at(f)
        row=fingers.measure(sh)
        audit.verify(row)
        m=body.evaluated_get(sh.office.depsgraph).data
        masks={name:fingers.read(m,'Finger'+name)>.5 for name in ['Index','Mid','Ring','Pinky','Thumb']}
        x=baseline.pop(f)
        y=xyz(body)
        r=xyz(fingers.subjects(sc)['rule'])
        result=inspect_pad.compare(x,y,r,faces(m),masks,faces(fingers.subjects(sc)['rule'].evaluated_get(sh.office.depsgraph).data))
        if f<=239 or f>=331:
            assert np.array_equal(x,y)
        else:
            outside=(fingers.read(m,'K40 skin')<.01)|(fingers.read(m,'K40 R fingers')>.01)
            assert np.array_equal(x[outside],y[outside])
            assert all(np.linalg.norm(y[use]-x[use],axis=1).max()<.001 for use in
                       (masks[n]&(x[:,2]<817.) for n in ('Ring','Pinky')))
        print('CHECK',f,result['flips'],result['hits'],result['max_mm'],[result[n]['after'] for n in ('Index','Mid')],flush=True)
        rows.append(dict(knuckle40=row,pressure=result))
    dump(OUT/'test.json',dict(code=sha(HERE/'load.py'),rows=rows))
    for row in rows:
        report=row['pressure']
        assert report['flips']==0 and not any(report['hits'].values())
    raise Done()
check.performance=start
with tempfile.TemporaryDirectory(dir=OUT)as temp:
    folder=Path(temp)
    dump(folder/'motion08.json',dict())
    try:check.inspect(folder)
    except Done:print('VERIFIED installed',flush=True)
