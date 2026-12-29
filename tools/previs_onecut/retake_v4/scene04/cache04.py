"""登録順を完全照合できる本光の時刻を、元ログとともに撮影台帳へ移す。"""
from project04 import *
import shutil
PREVIEW=CACHE/'preview01'
FINAL=CACHE/'final01'
def verify_preview():
    vote=read(LOCAL/'review.json')['previews'][-1]
    assert vote['verdict']=='PASS'and vote['cuts']==['PASS']*5 and vote['take']==PREVIEW.name
    assert sha(PREVIEW/'qa/validation.json')==vote['validation_sha256']
    validation=read(PREVIEW/'qa/validation.json')
    for k,v in validation['files'].items():assert sha(PREVIEW/k)==v,k
    for k,v in validation['sources'].items():assert sha(BASE/k)==v,k
    assert vote['movie_sha256']==sha(PREVIEW/read(PREVIEW/'movie.json')['mp4'])
    return vote
def clone(src,dst):
    if not dst.exists():shutil.copyfile(src,dst)
    assert sha(src)==sha(dst)
def prepare(take):
    vote=verify_preview()
    (take/'frames').mkdir(parents=True,exist_ok=True)
    (take/'qa').mkdir(exist_ok=True)
    for k in ('settings.json','entrance.json','registration.json'):clone(STILL/k,take/k)
    cfg=approved(take)
    assert not cfg['preview']
    old=read(STILL/'qa/capture.json')
    log=STILL/'fixed04.log'
    assert sha(log)==old['log']
    data=log.read_text().split('BEGIN_FRAME ')[1:]
    blocks={}
    for part in data:
        g,n=part.splitlines()[0].split()
        if g!='frames':continue
        end=f'SHOT {g} {n} '
        if end not in part:continue
        piece='BEGIN_FRAME '+part.split(end)[0]+end+part.split(end)[1].splitlines()[0]+'\n'
        assert int(n)not in blocks
        blocks[int(n)]=piece
    cache={}
    again=[]
    pieces=[]
    for key,row in sorted(old['files'].items()):
        if row['group']!='frames':continue
        f=row['frame']
        if row['source']!=STILL.name:
            assert row['source']=='still01'and f>=57
            again.append(f)
            continue
        record=read((STILL/key).with_suffix('.json'))
        assert record['settings']==sha(take/'settings.json')==old['config']
        assert record['registration']==sha(take/'registration.json')
        assert record['entrance']==sha(take/'entrance.json')
        assert record['samples']==32 and record['min_samples']==8 and abs(record['threshold']-.031)<1e-6
        assert record['sha256']==sha(STILL/key)==row['sha']
        assert row['metadata']==sha((STILL/key).with_suffix('.json'))
        assert row['source_log']==old['log'] and row['oidn']
        assert record['oidn_gpu'] and record['device']=='GPU'and not record['persistent']and not record['light_tree']
        assert not any(check_pose(record['camera'],T[f],f))
        section=blocks[f]
        for label in ('Path tracing on:', 'Denoising on:'):
            lines=[x.split('|')[-1].strip()for x in section.splitlines()if label in x]
            assert lines==row['gpu'][label] and all('Apple M5 Pro'in v and '(Metal)'in v for v in lines)
            assert len(lines)==(2 if 17<=f<=56 or 575<=f<=633 else 1)
        assert section.count('Type: OpenImageDenoise')==len(lines)
        assert abs(float(section.splitlines()[-1].split()[-1])-record['seconds'])<.00051
        for p in [Path(key),Path(key).with_suffix('.json')]:clone(STILL/p,take/p)
        pieces.append(section)
        cache[key]=dict(**row,block_sha256=hashlib.sha256(section.encode()).hexdigest())
    assert len(cache)==77 and len(again)==51
    log_prefix=''.join(pieces).encode()
    path=take/'fixed04.log'
    if path.exists():assert path.read_bytes().startswith(log_prefix)
    else:path.write_bytes(log_prefix)
    meta=dict(files=cache,unregistered_reshoot=again,source_log=old['log'],source_capture=sha(STILL/'qa/capture.json'),
        preview_validation=vote['validation_sha256'],prefix_bytes=len(log_prefix),prefix_sha=hashlib.sha256(log_prefix).hexdigest())
    if (take/'reuse.json').exists():assert read(take/'reuse.json')==meta
    else:dump(take/'reuse.json',meta)
    print('VERIFIED CACHE',len(cache),'reshoot',len(again),'new',END+1-len(cache))
if __name__=='__main__':prepare(FINAL)
