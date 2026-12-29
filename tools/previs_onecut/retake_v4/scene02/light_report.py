"""中止テイクと描画順序の対照を別に保存する。審査通過の記録にはしない。"""
from replay import *
from score import capture
from pickup import NEW,SAVED
import shutil

BASE=OUT/'light_order'
CASES=['cache_forward','cache_reverse','clean_forward','clean_reverse','reset_forward','reset_reverse']
EXAMPLES=['still04','still05']
PATCHES=dict(B=[412,254,554,480],animal=[1000,170,1145,390],sky=[300,0,710,105],ridge=[800,186,926,246])


def lamps(folder):
    logs=(folder/'cycles.log').read_text().split('BEGIN_FRAME ')[1:]
    answer={}
    for block in logs:
        frame=int(block.splitlines()[0])
        if frame not in [341,380,421,541,694,720,756]:continue
        def field(pattern):
            m=re.search(pattern,block)
            return int(m[1])if m else None
        answer[frame]=dict(lights=field(r'Total (\d+) lights'),emitters=field(r'with (\d+) emitters'),nodes=field(r'(\d+) additional nodes'))
    return answer


def source(folder):
    return folder.name


def summary(folder,f):
    a=luma(image(folder/'keys',f))
    output={'full':float(a.mean())}
    for name,(x,y,u,v) in PATCHES.items():
        output[name]=float(a[y:v,x:u].mean())
    return output


def compare(a,b,f):
    d=luma(image(a/'keys',f))-luma(image(b/'keys',f))
    output=dict(mae=float(abs(d).mean()),signed=float(d.mean()),peak=float(abs(d).max()))
    for name,(x,y,u,v) in PATCHES.items():
        output[name]=float(abs(d[y:v,x:u]).mean())
    return output


def retire():
    take=OUT/'still05'
    qa=take/'qa'
    logs=capture(take)
    assert {r['frame']for r in logs['frames']}==set(NEW)
    save(qa/'failed_capture.json',logs)
    work=OUT/'preview01'
    stop=capture(work)
    assert [r['frame'] for r in stop['frames']]==list(range(1,236))
    save(work/'qa/failed_capture.json',stop)
    save(work/'qa/status.json',dict(state='INTERRUPTED',last=235,reason='カメラ位置の上書き。F214で山並みが画面下端に突発出現。',
         capture_sha256=digest(work/'qa/failed_capture.json')))
    save(qa/'status.json',dict(state='FAILED',rendered=len(NEW),retired_copies=len(SAVED),
         reason='前半のカメラを修正。再撮影時に照明差が出たため後半の旧原画候補は全て不採用。静止画像とログは不具合調査のため保存。',
         retired_frames=SAVED,rendered_frames=NEW,capture_sha256=digest(qa/'failed_capture.json')))
    for p in (HERE/'shot_path.py',HERE/'survey.py',HERE/'terrain_check.py',HERE/'approach.py',HERE/'shoot.py',HERE/'light_order.py',HERE/'light_report.py'):
        dest=take/'code'/p.name
        dest.parent.mkdir(exist_ok=True)
        if not dest.exists():shutil.copy2(p,dest)
    print('RETIRED',len(logs['frames']),len(stop['frames']))


def report():
    cases=[OUT/k for k in EXAMPLES]+[BASE/k for k in CASES]
    metadata={}
    arr=[]
    for folder in cases:
        tag=folder.name
        meta=dict(light_tree=lamps(folder),means=summary(folder,694))
        if tag in CASES:
            logs=capture(folder)
            assert [r['frame']for r in logs['frames']]==[341,694]
            save(folder/'capture.json',logs)
            meta['capture_sha256']=digest(folder/'capture.json')
            meta['links_sha256']={str(f):digest(folder/f'links_{f}.json')for f in (341,694)}
        arr.append((tag+'  F694',image(folder/'keys',694)))
        metadata[tag]=meta
    montage(BASE/'order.png','撮影順とシーンキャッシュの対照 ／ すべて同じ1280×720、F694。',arr,736,414,2)
    checks=[]
    for first,second in [('still04','still05'),('cache_forward','cache_reverse'),('clean_forward','clean_reverse'),
                         ('reset_forward','reset_reverse'),('cache_reverse','clean_reverse'),('cache_forward','clean_forward'),('still04','clean_forward')]:
        a,b=[next(p for p in cases if p.name==k)for k in (first,second)]
        for f in [694,341]:
            item=dict(f=f,a=first,b=second,err=compare(a,b,f))
            if first in CASES:
                x,y=[read(p/f'links_{f}.json')for p in (a,b)]
                item['same']={k:x[k]==y[k]for k in ('lights','links','visible','world','tree')}
                item['changed_lamps']=[k for k in x['lights']if x['lights'][k]!=y['lights'][k]]
                item['changed_objects']=sorted(set(x['visible'])^set(y['visible']))
            checks.append(item)
            if f==694:print(first,second,item['err'],item.get('same'))
    for mode in ('cache','clean','reset'):
        group=[]
        for f in [341,694]:
            a,b=[image(BASE/(mode+'_'+n)/'keys',f)for n in ('forward','reverse')]
            q=Image.fromarray(np.clip(abs(np.array(a,float)-np.array(b,float))*5,0,255).astype('uint8'))
            group.extend([(f'F{f}  forward',a),(f'F{f}  reverse',b),('difference x5',q)])
        montage(BASE/(mode+'.png'),mode+'  F341→694、F694→341の同時刻対照と差分',group,586,330,3)
    save(BASE/'diagnosis.json',dict(patches=PATCHES,inputs=metadata,comparisons=checks,reset_sha256=digest(HERE/'link_reset.py'),
         instrument_sha256=digest(HERE/'light_order.py'),report_sha256=digest(Path(__file__))))


if __name__=='__main__':
    if 'retire' in sys.argv:retire()
    else:report()
