"""変更範囲外で旧静止原画を使う場合は、露光・依存元・Metalの行まで遡って照合する。"""
import shutil
from score import *
from approach import frames
from sheets import image

NEW=[341,340,342,214,249,215,213,250,248,343,339,216,251,217,247,212,1,38,68,99,120,139,175,204,226,246,278,310,338,337,344,345,346,347,211,218,219,220,252,253,254,255,256,257,258,259,260,291,292,293,305,306,307,318,326,330,334,350,353,354,355,360,366,372,373,374,380,421,541,694,720,756,2,3,4,5,6,7,8,9,10,11,12,13,14,15]
SAVED=[722,578,584,526,554,718,727,590,616,642,672,702,732,741,574,575,581,586,565,558,549,544,537,535,525,527,458,507,705,706,707,708,709,710,711,712,713,714,715,716,717,719,721,723,724,725,726,728,729,730,731,733,734,735]
FILES=['near.json','ballistic.json','palm.json','hands.json','clearance.json']
RETIRED='11bf30d31a645a3708136eded744c925167afbab86ba803b9674702b0b1134fb'


def proof(take):
    old=OUT/'still04'
    assert digest(old/'qa/validation.json')==RETIRED
    hashes=read(old/'qa/validation.json')['files']
    for p in [old/'camera.json',old/'settings.json',old/'qa/capture.json',
              *(old/k for k in FILES),*(MOTION/k for k in ('cast.json','load.json','target.json','dust.json','footprints.json'))]:
        assert hashes[str(p.relative_to(HOME))]==digest(p),p
    config=read(take/'settings.json')
    prior=read(old/'settings.json')
    assert config['source']==prior['source']==digest(MOTION/'stage.blend')
    assert {k:v for k,v in config.items() if k!='scripts'}=={k:v for k,v in prior.items() if k!='scripts'}
    rail='retake_v4/scene02/shot_path.py'
    assert {k for k,v in prior['scripts'].items() if config['scripts'][k]!=v}=={rail}
    assert all(digest(HOME/k)==v for k,v in config['scripts'].items())
    archive=old/'sources'/rail
    src=archive.read_text()
    assert digest(archive)==prior['scripts'][rail]
    current=(HOME/rail).read_text()
    assert src[src.index('def rims'):]==current[current.index('def rims'):]
    prev,curr=frames(old),frames(take)
    # 接地・光・演技の時系列を参照する区間全て。F405の補間導関数は今回追加した列。
    for f,r in prev.items():
        if f>=405:assert all(curr[f][k]==v for k,v in r.items()),f
    used={}
    for f in SAVED:
        assert f>=458
        # 視錐台で草株を選別するカメラ標本は当該ブロックでは最も早くてF345。
        for dt in [-.25,-.125,0,.125,.25]:
            assert curr[f+dt]==prev[f+dt]
    for f,r in prev.items():
        if f>=345:assert curr[f]['camera_world']==r['camera_world'] and curr[f]['projection']==r['projection']
    records=capture(old)
    logs=read(old/'qa/capture.json')
    assert records['frames']==logs['frames'] and records['cycles_sha256']==logs['cycles_sha256']
    for p in FILES:
        q=take/p
        if not q.exists():shutil.copy2(old/p,q)
        assert digest(q)==digest(old/p)
        used[p]=digest(q)
    return dict(from_take=old.name,cycles_sha256=records['cycles_sha256'],validation_sha256=RETIRED,
                stage_sha256=prior['source'],proof=used,candidate_records=records['frames'])


def prepare(take):
    qa=take/'qa'
    qa.mkdir(exist_ok=True)
    report=proof(take)
    logs=report.pop('candidate_records')
    report['frames']=[]
    old=OUT/report['from_take']
    for r in logs:
        f=r['frame']
        if f not in SAVED:continue
        for suffix in ('png','json'):
            src=old/f'keys/{f:04}.{suffix}'
            dest=take/f'keys/{f:04}.{suffix}'
            if not dest.exists():shutil.copy2(src,dest)
            assert digest(dest)==digest(src)
        report['frames'].append(dict(**r,source_take=old.name))
    assert len(report['frames'])==len(SAVED)
    save(qa/'pickup.json',report)


def verified(take):
    now=capture(take)
    taken={r['frame']for r in now['frames']}
    assert set(NEW)<=taken
    source=take/'qa/pickup.json'
    if source.exists():
        records=read(source)
        baseline=proof(take)
        assert set(NEW)==taken and not taken.intersection(SAVED)
        assert records['frames']==[dict(**r,source_take=baseline['from_take'])for r in baseline['candidate_records']if r['frame']in SAVED]
        for r in records['frames']:
            assert digest(take/f"keys/{r['frame']:04}.png")==r['sha256']
        now.update(pickup=records['from_take'],pickup_log=records['cycles_sha256'],
                   pickup_count=len(records['frames']),new_count=len(taken))
        now['frames']=sorted([dict(**r,source_take=take.name)for r in now['frames']]+records['frames'],key=lambda r:r['frame'])
    assert set(NEW+SAVED)=={r['frame']for r in now['frames']}
    return now


if __name__=='__main__':prepare(OUT/sys.argv[1])
