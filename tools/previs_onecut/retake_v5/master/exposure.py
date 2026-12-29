"""本番の各原画の撮影記録を読み、制作機、露光、解像度、時間、演算装置の根拠をまとめる。"""
from collections import Counter,defaultdict
from struct import unpack
from plates import intervals
from printing import *


def profile(folder):
    number=int(folder.parent.name[-2:])
    if folder.is_relative_to(OLD):
        log={1:'cycles',2:'cycles',3:'still03',4:'fixed04',5:'final05',7:'shoot07_local'}[number]
    else:
        log={1:'stars'if folder.name==SKY[2]else 'bridge',2:'cycles',4:'expose',
             6:'crescendo'if folder.name=='native09'else 'expose'}[number]
    path=folder/f'{log}.log'
    trace=path.read_text(errors='replace').splitlines()
    records={}
    for key,phrase in (('render','Path tracing on:'),('denoiser','Denoising on:')):
        matches=[s.strip()for s in trace if phrase in s and 'METAL_Apple M5 Pro' in s]
        assert matches,(path,phrase)
        records[key]=dict(example=matches[0],mentions=len(matches))
    settings=folder/{6:'camera.json',7:'source.json'}.get(number,'settings.json')
    r=read(settings)
    assert r['blender']=='5.3.1'
    if number==7:
        assert r['profile']=='native' and 'Apple M5 Pro' in str(r['hardware'])
    else:
        assert r['fps']==FPS and r['device']in ('Metal M5 Pro','GPU')
        assert r.get('denoiser',r.get('denoise'))=='OPENIMAGEDENOISE'
        if r['device']=='GPU':assert r['oidn_gpu']
        if number==6:
            assert r['shutter']==[True,.5,'CENTER'] and r['resolution']==[1280,720,100]
        elif number==2 and folder.is_relative_to(VAULT):
            assert r['preview']is False and r['shutter']==.5
        else:
            assert r['shutter']==.5 and r.get('position',r.get('center'))=='CENTER'
            assert r.get('resolution',r.get('size'))==[1280,720]
    return dict(log=path.name,log_sha256=sha(path),records=records,
                settings=settings.name,sha256=sha(settings),blender=r['blender'])


def check_frame(row):
    s=row['scene']
    p=BASE/row.get('capture',row['input'])
    header=p.with_suffix('.json')
    z=read(header)
    assert z['sha256']==row['input_hash']==sha(p)
    with p.open('rb')as f:
        first=f.read(24)
    assert first[:8]==b'\x89PNG\r\n\x1a\n' and unpack('>II',first[16:])==(1280,720)
    if s==7:
        setting=z['state']['setting']
        assert setting['device']=='GPU' and setting['oidn_gpu'] and setting['denoiser']=='OPENIMAGEDENOISE'
        assert setting['fps']==[FPS,1.] and setting['sensor']==[1280,720,100,1.,1.]
        assert setting['shutter']==[True,'CENTER',.5]
        t=row['frame']
        assert z['exposure']==[t-.25,t+.25]
    elif s==1 and not row['shoot']:
        assert z['motion_blur']
    else:
        cam=z['camera']
        assert cam['shutter_frames']==.5 and cam['shutter_position']=='CENTER'
        if 'motion_blur'in z:assert z['motion_blur']
    samples=z.get('samples')
    folder=p.parents[1]
    if not samples:
        assert s==2 and row['shoot']
        settings=folder/'settings.json'
        assert z['settings']==sha(settings)
        samples=read(settings)['samples']
    return folder,dict(G=row['G'],samples=samples,source=sha(header))


def table(rows):
    counts=Counter()
    shots=defaultdict(list)
    for row in rows:
        folder,entry=check_frame(row)
        shots[folder].append(entry)
        counts[entry['samples']]+=1
    catalog={}
    for folder,entries in shots.items():
        original=profile(folder)
        label=intervals(x['G']for x in entries)
        catalog[str(folder.relative_to(BASE))]=dict(**original,count=len(entries),G=label,receipts=entries)
    return dict(plates=len(rows),samples=counts,sources=catalog)


def check(stage,index):
    assert stage=='C'
    before(stage)
    wd=book(stage,index)
    path=wd/'order.json'
    sequence=read(path)
    assert len(sequence)==sum(LENGTHS)
    for expected,actual in zip(records(),sequence,strict=True):assert expected.items()<=actual.items()
    result=table(sequence)
    save(wd/'exposure.json',dict(script=sha(Path(__file__)),order=sha(path),
        width=1280,height=720,fps=FPS,center=True,shutter=.5,device='METAL',denoiser='OPENIMAGEDENOISE',**result))
    print('撮影記録',result['plates'],len(result['sources']),dict(result['samples']),flush=True)


if __name__=='__main__':check(*sys.argv[1:])
