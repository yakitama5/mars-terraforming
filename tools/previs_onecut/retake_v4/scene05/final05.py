"""本線の同条件キャッシュ照合と未撮影原画。過去の試写・対照画像は取り込まない。"""
import sys,fcntl,shutil
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from approve05 import *
TAKE=HERE/'final01'
PREVIEW=HERE/'preview02'
def prepare(folder):
    from proof05 import collect
    verify(folder)
    accepted=read(SRC/'review.json')['previews'][-1]
    assert accepted['take']==PREVIEW.name and accepted['verdict']=='PASS'and accepted['cuts']==['PASS']*4
    assert not accepted['required_fixes'] and accepted['state']=='COMPLETE'
    for k,v in accepted['evidence'].items():assert sha(HERE/k)==v,k
    for k,v in read(PREVIEW/'qa/validation.json')['sources'].items():assert sha(BASE/k)==v,k
    ledger=read(STILL/'qa/capture.json')
    logs=json.loads(json.dumps(collect(STILL)))
    assert logs==ledger['files']
    files={}
    for k,item in logs.items():
        if item['group']!='frames':continue
        rec=read((STILL/k).with_suffix('.json'))
        f=rec['frame']
        assert rec['size']==[1280,720] and rec['samples']==32 and rec['seed']==0 and rec['adaptive']
        assert rec['clamp']==[13,6] and rec['G']==2052+f and rec['mode']==('entry'if f<=16 else 'launch')
        assert rec['camera']['global_time_s']==(2051+f)/30
        assert rec['gpu_oidn']and rec['device']=='GPU'and rec['denoise']=='OPENIMAGEDENOISE'
        assert rec['camera']['shutter_frames']==.5 and rec['camera']['fps']==30
        files[k]=item
    assert len(files)==138
    seal(folder/'cache01.json',dict(still=sha(folder/'approved.json'),preview=accepted,logs=ledger['logs'],files=files,
         code=sha(Path(__file__)),post=sha(SRC/'post05.py'),launcher=sha(LOCAL/'launch04.py')))
    print('VERIFIED 138 signed stills and preview02',flush=True)
def render(folder,mode,spec):
    sys.path.insert(0,str(SRC))
    import bpy,numpy as np,shoot05 as camera
    from post05 import evaluated
    table=read(folder/'cache01.json')
    assert table['code']==sha(Path(__file__)) and table['post']==sha(SRC/'post05.py')
    shot=camera.rig(bpy.context.scene,folder,mode)
    rd=shot.sc.render
    assert not shot.preview and (rd.resolution_x,rd.resolution_y,rd.pixel_aspect_x,rd.pixel_aspect_y)==(1280,720,1,1)
    for k in ('registration','entrance','keys','incoming','settings','approach','outgoing','track','shift',mode+'_source'):
        assert sha(folder/f'{k}.json')==sha(STILL/f'{k}.json'),k
    if mode=='launch':assert sha(folder/'launch_order.json')==sha(STILL/'launch_order.json')
    base=camera.update
    def update(driver,group,f):
        r=base(driver,group,f)
        assert r['samples']==32 and r['adaptive'] and r['minimum']==8 and abs(r['threshold']-.031)<1e-6
        assert r['clamp']==[13.,6.] and not r['animated'] and r['seed']==0
        flow=evaluated(driver)if mode=='launch'else {}
        if f>=247:
            for o in read(LAB/f'survey_b/{f:04}.json')['state']['components']:
                if o['visible']:assert flow[o['name']]==camera.array_hash(np.asarray(o['matrix'],'f'))
        r.update(approved=table['still'],exposure_clock=(2051+f)/30,evaluated=flow)
        return r
    camera.update=update
    for group,f in camera.sequence(spec):
        key=f'{group}/{f:04}.png'
        target=folder/key
        target.parent.mkdir(exist_ok=True)
        if key in table['files'] and not target.with_suffix('.json').exists():
            record=table['files'][key]
            src=STILL/key
            data=src.with_suffix('.json')
            assert sha(data)==record['json']and sha(src)==record['sha256']
            row=json.loads(json.dumps(update(shot,group,f),default=lambda v:v.item()))
            original=read(data)
            diff=[k for k in original if k not in ('seconds','sha256') and original[k]!=row[k]]
            if diff:
                print('STEP new render after mismatch',f,diff,flush=True)
            else:
                shutil.copyfile(src,target)
                assert sha(target)==record['sha256']
                row.update(sha256=record['sha256'],seconds=record['seconds'],original_json=record['json'])
                dump(target.with_suffix('.json'),row)
                print('VERIFIED CACHE',f,flush=True)
                continue
        camera.shoot(shot,folder,f'{group}:{f}')
def main():
    if '--'in sys.argv:
        i=sys.argv.index('--')
        render(Path(sys.argv[i+1]),*sys.argv[i+2:i+4])
    elif sys.argv[1]=='prepare':prepare(TAKE)
    else:
        import launch04
        assert not (TAKE/'movie.json').exists()
        assert sha(LAND)==read(TAKE/'approved.json')['land']
        assert sha(LOCAL/'launch04.py')==read(TAKE/'cache01.json')['launcher']
        launch04.LOCAL=SRC
        with (HERE/'render.lock').open('a')as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            for mode,command in [('entry','frames:0..16'),('launch','frames:17..263'),
                   ('entry','frames:0,1,16;restart:16,0'),('launch','frames:17,18,235,259,263;restart:263,261,241,235,151,144,123,84,45,18,17')]:
                launch04.work('final05',LAND,TAKE,[mode,command])
if __name__=='__main__':main()
