"""上部外板で判定外となった初回と、点火前後を一区間で取り直す試写を分ける。"""
import sys,shutil,fcntl
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base05 import *
FIRST=HERE/'preview01'
START,STOP=134,155
def prepare(folder):
    # 画像、ハッシュ、差分を持つ第一試写を完全に保全。監督の承認履歴は別に管理する。
    approval=read(FIRST/'approved.json')
    assert approval['approval']==read(SRC/'review.json')['stills'][-1]
    assert sha(LAND)==approval['land']
    for p,v in approval['scripts'].items():assert sha(SRC/p)==v
    assert sha(FIRST/'qa/capture.json')==read(FIRST/'movie.json')['capture_sha256']
    validation=read(FIRST/'qa/validation.json')
    for p,v in validation['files'].items():assert sha(FIRST/p)==v,p
    initial=read(FIRST/'qa/optics.json')
    assert max(r['skin']for r in initial.values())>=4
    matched={}
    def keep(rel):
        p=FIRST/rel;q=folder/rel
        q.parent.mkdir(parents=True,exist_ok=True)
        if not q.exists():shutil.copyfile(p,q)
        assert sha(q)==sha(p)
        matched[str(rel)]=sha(q)
    for rel in ('approved.json','entry_source.json','launch_source.json','launch_order.json','registration.json',
                'settings.json','keys.json','incoming.json','approach.json','outgoing.json','track.json','shift.json','entrance.json'):
        keep(rel)
    records=read(FIRST/'qa/capture.json')['files']
    for filename,r in records.items():
        if START<=r['frame']<=STOP:continue
        rel=Path(filename)
        assert sha(FIRST/filename)==r['sha256'] and sha((FIRST/rel).with_suffix('.json'))==r['json']
        keep(rel);keep(rel.with_suffix('.json'))
    assert not (folder/'movie.json').exists()
    decision=dict(initial=initial,validation=sha(FIRST/'qa/validation.json'),log=sha(FIRST/'reel05.log'),
            take='preview01',range=[START,STOP],samples=32,minimum=8,threshold=.031,source=sha(Path(__file__)),files=matched)
    seal(folder/'window.json',decision)
    print('VERIFIED preflight',len(matched),flush=True)
def render(folder,command):
    sys.path.insert(0,str(SRC))
    import bpy,shoot05,effects05,post05
    assert Path(shoot05.__file__).parent==SRC
    shot=shoot05.rig(bpy.context.scene,folder,'launch')
    assert shot.preview and list(read(folder/'window.json')['range'])==[START,STOP]
    original=effects05.controls
    def samples(driver,group,f):
        assert START<=f<=STOP
        original(driver,group,f)
        cy=driver.sc.cycles
        cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold=32,8,.031
    effects05.controls=samples
    source=shoot05.update
    def check(driver,group,f):
        r=source(driver,group,f)
        r.update(approved=sha(folder/'approved.json'),evaluated=post05.evaluated(driver),exposure_clock=(2051+f)/30,
                 sampling_override=sha(folder/'window.json'))
        raw=read(FIRST/f'frames/{f:04}.json')
        normalized=json.loads(json.dumps(r,default=lambda x:x.item()))
        diff={k for k in raw if raw[k]!=normalized.get(k)}
        assert diff<={'group','samples','minimum','threshold','seconds','sha256'},(f,diff)
        assert (r['samples'],r['minimum'])==(32,8)
        return r
    shoot05.update=check
    shoot05.shoot(shot,folder,command)
def run():
    import launch04
    folder=HERE/'preview02'
    with (HERE/'render.lock').open('a')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        prepare(folder)
        launch04.LOCAL=SRC
        for spec in (f'frames:{START}..{STOP}','frames:134,144,155;restart:151,144'):
            launch04.work('window05',LAND,folder,[spec])
if __name__=='__main__':
    if '--'in sys.argv:
        i=sys.argv.index('--')
        render(Path(sys.argv[i+1]),sys.argv[i+2])
    else:run()
