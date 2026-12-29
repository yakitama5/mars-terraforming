"""原画の書斎だけを組み、CPUで改修前後の評価済み位置と照明を照合。"""
from pathlib import Path
import sys,json,tempfile,hashlib
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"bench29"),str(HERE.parent/'scene04'),str(HERE.parent/'drawing25')]
import assemblycheck as check,motion12Film,nail_bed,dimension,leader,vellum,instruments25,finish29
import numpy as np
from basis04 import dump,sha
from timing04 import source
from designer_source import BODY
OUT=check.OUT/"knuckle40"
OUT.mkdir(exist_ok=True)
import audit,motion12Ready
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
    import fingers
    import sight
    from desk_check import faces
    def check_sight(f):
        camera=OUT.parent/'scene04/bench29A/frames'/f'{f:04}.json'
        if not camera.is_file():return
        eye=np.array(json.loads(camera.read_text())['camera']['position_m'])
        obj=body.evaluated_get(sh.office.depsgraph)
        eye=(np.linalg.inv(np.array(obj.matrix_world,float))@np.r_[eye,1.])[:3]
        unit=1000.*obj.matrix_world.to_scale().x
        m=obj.data
        tri=faces(m)
        seam=fingers.read(m,'K40 seam')>.45
        arm=fingers.read(m,'K40 left')>.45
        cloth=sc.objects[fingers.LEFT].evaluated_get(sh.office.depsgraph)
        assert np.allclose(cloth.matrix_world,obj.matrix_world)
        extra=(fingers.read(cloth.data,'position').astype(float)*unit,faces(cloth.data))
        result={}
        for name in ('K40 before','position'):
            p=fingers.read(m,name).astype(float)*unit
            result[name]=sight.sight(p,tri,seam,arm,eye*unit,extra if name=="position" else None)
        assert result['position']['visible']==result['position']['unresolved']==0,result
        return result
    def at(f):
        active=sh.study.update(sh.office,max(36,source(f)))
        assert active[1] and active[2],(f,active)
        sc.frame_set(int(f),subframe=f-int(f))
        sh.office.update()
    def snapshot():
        graph=sh.office.depsgraph
        info=dict(lights={o.name:[o.data.energy,list(o.data.color),list(o.matrix_world.translation)]
                         for o in sc.objects if o.type=='LIGHT'},
                  cameras={o.name:[o.data.lens,list(o.matrix_world.translation)] for o in sc.objects if o.type=='CAMERA'},
                  lid=sh.tear.default_value,length=sh.drawn.default_value,ev=sc.view_settings.exposure)
        for ob in [*fingers.subjects(sc).values(),sc.objects[fingers.BAND],body]:
            obj=ob.evaluated_get(graph)
            m=obj.data
            key='K40 before' if ob==body and m.attributes.get('K40 before') else 'position'
            p=fingers.read(m,key)
            if ob.name==fingers.BAND:p=p[np.lexsort(p.T)]
            info[ob.name]=hashlib.sha256(p.tobytes()+np.array(obj.matrix_world).tobytes()).hexdigest()
        return info
    keyframes=[80,110,120,138,156,175,190,230,270,290,307,325,350]
    before={}
    for f in keyframes:
        at(f)
        before[f]=snapshot()
    at(120)
    fingers.install(sh)
    sys.path.insert(0,str(HERE.parent/'master'))
    import occupied
    sys.path.pop(0)
    fingers.include_in_matte()
    fingers.include_in_matte()
    _,_,parts,_=occupied.collect(sh,[BODY,fingers.BAND])
    assert set(parts)=={BODY,fingers.BAND,fingers.LEFT}
    frozen={int(p.stem)/32 for p in (OUT.parent/'scene04/motion12').glob('0*.npz')}
    wider='full' in sys.argv
    frames=sorted(set(range(1,424) if wider else keyframes)|frozen|{307.25,307.75,310.5,313.75,154.5,175.5})
    failures=[]
    name='full' if wider else 'samples'
    signature={p.name:sha(p) for p in HERE.glob('*.py')}
    report=dict(original=before,source=signature,parts=parts,frames=[],failed=failures)
    with (OUT/(name+'.jsonl')).open('w') as log:
        for t in frames:
            f=int(t) if int(t)==t else t
            if not 28<=max(36,source(f))<=494:continue
            at(f)
            error=check.frame04.mesh_probe(sh,f)
            if f in frozen:assert error is not None
            if f in before:
                now=snapshot()
                assert before[f]==now,(f,[k for k in now if before[f][k]!=now[k]])
            row=dict(assembly=f,original_mm=error,sight=check_sight(f),knuckle40=fingers.measure(sh))
            print(json.dumps(row),file=log,flush=True)
            try:audit.verify(row['knuckle40'])
            except AssertionError as e:
                failures.append(f)
                print('FAILED sample',f,str(e)[:220],flush=True)
            report['frames'].append(row)
            if f in keyframes or len(report['frames'])%10==0:print('MEASURED',f,flush=True)
    assert signature=={p.name:sha(p) for p in HERE.glob('*.py')}
    dump(OUT/(name+'.json'),report)
    assert not failures,failures
    print('VERIFIED samples',len(report['frames']),flush=True)
    raise Done()
check.performance=start
with tempfile.TemporaryDirectory(dir=OUT)as temp:
    folder=Path(temp)
    dump(folder/'motion08.json',dict())
    try:check.inspect(folder)
    except Done:print('VERIFIED installed',flush=True)
