"""原画の書斎だけを組み、CPUで改修前後の評価済み位置と接触を照合。"""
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
OUT=check.OUT/"thenar75"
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
    from still67 import compare_pose
    from pressure65 import load
    from thought64.inspect_pose import prepare,sample,gaps_check,screen
    from mathutils import Matrix
    import frame04
    compare_pose.install(sh)
    load.install(sh)
    at(120)
    from thenar75 import tissue
    def evaluated():
        return body.evaluated_get(sh.office.depsgraph).data
    tag,groups,parts=prepare(body,evaluated(),fingers)
    frames=[120,80,110,131,134,138,143,150,155,157,239,290,307,331]
    before={}
    for f in frames:
        at(f)
        before[f]=fingers.read(evaluated(),'position')
    at(120)
    tissue.install(sh)
    rows=[]
    for f in frames:
        at(f)
        probe=frame04.mesh_probe(sh,f)
        result=fingers.measure(sh)
        print('CHECK',f,result['max_mm'],result['flips'],result['contacts']['chin'],flush=True)
        audit.verify(result)
        m=evaluated()
        dx=np.linalg.norm(fingers.read(m,'position')-before[f],axis=1)*body.matrix_world.to_scale().x*1000
        delta={k:float(dx[tag==k].max()) for k in np.unique(tag[dx>0])}
        print('DELTA',f,delta,flush=True)
        if f>=155:
            assert not delta and not fingers.read(m,'T75 force').any()
        else:
            assert all(k in ['L_Thumb1','L_Thumb2','L_Index1','L_Hand','L_Forearm','L_Mid1'] for k in delta)
        x,hits,gaps,trees=sample(body,sh,fingers,groups,parts,Matrix.Identity(4))
        collisions=gaps_check(x,parts,trees)
        print('HITS',f,collisions,flush=True)
        if f<=155:assert not collisions
        row=dict(frame=f,probe=probe,pose=sh.pose_comparison,audit=result,delta_mm=delta,hits=collisions)
        if f in [110,120]:
            row['screen']=screen(x,tag,parts,trees,OUT.parent/'scene04/still67A3/frames'/('%04d.json'%f))
        rows.append(row)
    dump(OUT/'test.json',dict(rows=rows,sha=sha(Path(tissue.__file__))))
    raise Done()
check.performance=start
with tempfile.TemporaryDirectory(dir=OUT)as temp:
    folder=Path(temp)
    dump(folder/'motion08.json',dict())
    try:check.inspect(folder)
    except Done:print('VERIFIED installed',flush=True)
