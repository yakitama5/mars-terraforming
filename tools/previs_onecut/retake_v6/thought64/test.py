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
OUT=check.OUT/"thought64"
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
    at(120)
    hand.install(sh)
    at(120)
    from candidate import curves
    from mathutils import Matrix
    from inspect_pose import prepare,sample,gaps_check,screen,motion
    import gesture
    tag,groups,parts=prepare(body,body.evaluated_get(sh.office.depsgraph).data,fingers)
    def inspect(f):
        at(f)
        x,hits,gaps,trees=sample(body,sh,fingers,groups,parts,Matrix.Identity(4))
        collisions=gaps_check(x,parts,trees)
        data=dict(f=f,gaps=gaps,hits=collisions)
        if f in [110,120]:
            meta=OUT.parent/'scene04/slate58A/frames'/('%04d.json'%f)
            data['screen']=screen(x,tag,parts,trees,meta)
        print('POSE',data,flush=True)
        return data
    def state():
        result={}
        for c in curves(rig.animation_data.action):
            change=any('L_'+k in c.data_path for k in gesture.POSE)
            pts=[tuple(p.co) for p in c.keyframe_points if not change or p.co.x>=157]
            result[(c.data_path,c.array_index)]=hashlib.sha256(np.array(pts).tobytes()).hexdigest()
        return result
    before=state()
    original=[inspect(f) for f in [80,110,120,131,138,156,160]]
    gesture.install(sh)
    assert state()==before
    rows=[]
    tests=[]
    for f in [80,110,120,131,138,156,160,307]:
        at(f)
        row=fingers.measure(sh)
        tests.append(row)
        print('AUDIT',f,row['contacts']['chin'],row['flips'],flush=True)
    for f in sorted(set(range(80,161))|set(np.arange(129.25,139.,.5).tolist())):
        rows.append(inspect(f))
    dump(OUT/'test.json',dict(code=sha(HERE/'gesture.py'),before=original,after=rows,audits=tests,speed=motion(rig,curves,gesture.POSE)))
    for row in tests:audit.verify(row)
    assert not any(r['hits'] for r in rows)
    raise Done()
check.performance=start
with tempfile.TemporaryDirectory(dir=OUT)as temp:
    folder=Path(temp)
    dump(folder/'motion08.json',dict())
    try:check.inspect(folder)
    except Done:print('VERIFIED installed',flush=True)
