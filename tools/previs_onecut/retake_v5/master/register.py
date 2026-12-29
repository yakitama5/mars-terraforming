"""審査前の提出物と撮影履歴の控え。判定は保存された独立審査からのみ読む。"""
import datetime as dt
from printing import *


def audit_queue():
    records=[json.loads(x)for x in (VAULT/'cycles.lock').read_text().splitlines()]
    started=None
    runs=[]
    for r in records:
        t=dt.datetime.fromisoformat(r['timestamp'])
        if r['operation']=='start':
            assert started is None
            started=(r,t)
        else:
            assert started and r['pid']==started[0]['pid'] and r['args']==started[0]['args']
            assert t>=started[1]
            runs.append(dict(start=started[0]['timestamp'],finish=r['timestamp'],seconds=(t-started[1]).total_seconds(),
                           pid=r['pid'],code=r['code'],status=r['operation'],job=r['args']))
            started=None
    assert started is None
    return dict(maximum_simultaneous=1,sessions=runs,
           seconds=sum(r['seconds']for r in runs),exit_nonzero=sum(r['code']!=0 for r in runs))


def register(stage,index):
    refs=before(stage)
    wd=book(stage,index)
    if (wd/'submission.json').exists():
        raise FileExistsError(f'提出済みの回は変更できません {wd}')
    if int(index)>1:
        prior=ALBUM/f'{stage}{int(index)-1:02}.md'
        assert re.search(rf'^VERDICT: .*Gate {stage} FAIL$',prior.read_text(),re.M),prior
    files={}
    if stage=='A':
        for s in (1,2,4,6):
            folder=wd/f'{s:02}'
            assert (folder/'evidence.json').is_file()
        for i,take in SKY.items():
            folder=VAULT/'scene01'/take
            s=read(folder/'settings.json')
            assert s['scene']==i and all(sha(BASE/k)==v for k,v in s['scripts'].items())
        for s,name in [(2,S2),(4,S4),*((6,d.name)for d in cameras(S6))]:scripts(s,name)
    if stage in ['B','C']:
        for file in ['sheets.json','continuity.json','realtime.json','quality.json','readout.json','frames.json','stream.json','joins.json','sampling.json']:
            assert (wd/file).is_file()
    if stage=='C':
        for file in ['exposure.json','preserved.json']:assert (wd/file).is_file()
    if stage in ('D','E'):
        pair=read(wd/'masters.json')
        assert pair['approvals']==refs
        assert pair['sfx']['sha256']==sha(SOUND) and pair['silent']['sha256']==sha(SILENT)
        assert pair['cues']==sha(SRC/'audio/audio_cues_v5.json')
        assert pair['manifest']==sha(SRC/'audio/sfx_cache/sfx_manifest.json')
        assert pair['sfx']['video']==pair['silent']['video']
    if stage=='D':
        recovery=read(wd/'recovery.json')
        assert recovery['movie']==pair['sfx']['sha256']==sha(wd/SOUND.name)
        assert recovery['events']==pair['number_of_cues']
        assert read(wd/'sound/audit.json')==read(wd/'studio/audit.json')==[]
        for file in ['meter','stems','alignment']:assert (wd/f'sound/{file}.json').is_file()
    if stage=='E':
        for file in ['archive','comparison','room','play-silent','play-sfx','native','inspection',
                     'unpacked/result','ui/browser','ui/webkit','ui/projection']:
            assert (wd/f'{file}.json').is_file()
    for path in sorted(wd.rglob('*')):
        if path.is_file() and not path.is_symlink() and path.name!='submission.json':
            files[str(path.relative_to(wd))]=sha(path)
    assert files
    queue=audit_queue()
    config=dict(stage=stage,attempt=index,previous=refs,files=files,queue=queue,original=sha(ORIGINAL),
            records=list(LENGTHS),bridge=SKY,s2=S2,s4=S4,s6=S6)
    save(wd/'submission.json',config)
    print(stage,index,len(files),sha(wd/'submission.json'),queue['exit_nonzero'],len(queue['sessions']))


if __name__=='__main__':register(*sys.argv[1:])
