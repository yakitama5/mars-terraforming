"""試写用と本番用の原画を通し番号で参照できるようにする。元画像は読み取り専用。"""
from concurrent.futures import ThreadPoolExecutor
import os
import re
from clockwork import *
from panels import picture,png
from plates import scripts,book,exposed,cameras
import crosswind
import cv2

S2='gate04'
S4='native01'
S6='09'
PROXY={2:'preview01',4:'preview01',6:'preview01'}
FULL2='final01'
ALBUM=SRC/'reviews'
REVIEW_ITEMS=dict(A=9,B=10,C=11,D=9,E=5)
cv2.setNumThreads(1)


def pass_record(gate):
    latest=sorted(ALBUM.glob(f'{gate}[0-9][0-9].md'))
    if not latest:raise RuntimeError('判定前のゲート '+gate)
    p=latest[-1]
    assert 1<=int(p.stem[1:])<=50,p
    content=p.read_text()
    decision=re.search(r'VERDICT: PASS\s+(\d+)\s*/\s*(\d+)\b',content)
    cuts=re.findall(r'^CUT\s+(\S+):\s+(PASS|FAIL|BLOCKED)\s*\|',content,flags=re.M)
    assert decision and int(decision[1])==int(decision[2])==len(cuts)>0,p
    expected={f'{i:02}'for i in range(1,REVIEW_ITEMS[gate]+1)}
    assert len(cuts)==len(expected) and {k for k,v in cuts if v=='PASS'}==expected,p
    assert len(re.findall('^VERDICT:',content,flags=re.M))==1,p
    assert f'Gate {gate} PASS'in content and f'Gate {gate} FAIL'not in content,p
    return p


def before(stage):
    assert stage in 'ABCDE' and len(stage)==1
    return {k:sha(pass_record(k)) for k in 'ABCDE'[:'ABCDE'.index(stage)]}


def native06(f):
    return exposed(S6,f)


def field_take(f,proxy):
    if crosswind.START<=f<=crosswind.END:return crosswind.TAKES[proxy]
    return PROXY[2] if proxy else FULL2


def raw_source(row,proxy):
    s,f,K=row['scene'],row['frame'],row['old_frame']
    if not row['shoot']:return previous(s,K)
    if special(s,f):return VAULT/'scene01'/SKY[s]/f'frames/{f:04}.png'
    if s==2:return VAULT/'scene02'/field_take(f,proxy)/f'frames/{f:04}.png'
    if proxy:return VAULT/f'scene{s:02}'/PROXY[s]/f'frames/{f:04}.png'
    if s==4:return VAULT/'scene04'/S4/f'frames/{f:04}.png'
    if s==6:return native06(f)
    raise ValueError(s)


def ingest(row,proxy):
    s,f,K=row['scene'],row['frame'],row['old_frame']
    src=raw_source(row,proxy)
    path=src.with_suffix('.json')
    r=read(path)
    assert r['sha256']==sha(src),src
    house=src.parents[1]
    plate=src
    if row['shoot']:
        assert r['frame']==f
        if special(s,f):
            assert r['scene']==s and r['frame']==K and r['group']=='frames'
            assert r['rail']==sha(house/'rail.json') and r['settings']==sha(house/'settings.json')
            assert r['camera']['shutter_frames']==.5 and r['camera']['shutter_position']=='CENTER'
            if s==2:
                assert r['restored']==(f>sun.END)
                if r['restored']:
                    old=read(previous(s,f).with_suffix('.json'))
                    for key in ['camera_world','lens_mm','focus_m','exposure_ev','fstop','shift','clip_m']:
                        assert r['camera'][key]==old['camera'][key]
                    for key in ['field_block','lighting','layer_counts']:assert r[key]==old[key]
                    if starlight(s,f)>0:
                        assert old['sha256']==reference()[row['old_G']-1]['source']==sha(previous(s,f))
                        row.update(coexposure=old['sha256'],old_weight=starlight(s,f))
            if s==1:assert r['area']['sha256']==sha(src.with_suffix('.exr'))
        elif s==2:
            assert r['source']==K
            if r.get('origin')!='scene02':
                assert not proxy,('試写区間に縮小原画が混在',src)
                plate=Path(r['origin'])
                assert plate==VAULT/'scene02'/S2/f'frames/{f:04}.png'
                assert sha(plate)==r['origin_sha256']
                assert sha(plate)==r['sha256']
                r=read(plate.with_suffix('.json'))
                assert r['sha256']==sha(plate) and r['frame']==f and r['source']==K
            assert r['settings']==sha(plate.parents[1]/'settings.json') and abs(r['actual_frame']-K)<.0001
        elif s==4:
            assert r['v5_arc']==sha(house/'arc.json') and r['assembly_clock']==K and r['actor_clock']==f
        else:
            assert r['identity']==sha(house/'camera.json') and r['variant']=='main'
            ref=read(previous(s,f).with_suffix('.json'))
            assert {k:v for k,v in r['body']['geometry'].items() if not k.startswith('Lunar surface')}=={
                k:v for k,v in ref['body']['geometry'].items() if not k.startswith('Lunar surface')}
            for prop in ['lights','press','sky','sun']:assert r['body'][prop]==ref['body'][prop]
            if not proxy:assert r['optics']==ref['optics'],src
            if f<=101 or f>=344:
                for k in ['camera_world','focus_m','fstop','lens_mm','exposure_ev']:
                    assert r['camera'][k]==ref['camera'][k],(f,k)
        row.update(capture=str(plate.relative_to(BASE)),seconds=r['seconds'],samples=r.get('samples'))
    else:
        orig=reference()[int(row['old_G'])-1]
        assert orig['source']==r['sha256'] and orig['frame']==K and orig['scene']==s
    row.update(input=str(src.relative_to(BASE)),input_hash=sha(src),receipt=sha(path))
    return src


def same_camera(a,s,f):
    weight=starlight(s,f)
    if not weight:return a
    assert s==2 and f==source(s,f) and f>sun.END
    return cv2.addWeighted(a,1-weight,picture(previous(s,f)),weight,0.)


def reduce_preview(a):
    # 720pでだけ存在する区間用。縮小で折り返す高周波を入力の半画素幅で抑える。
    # 480p実露光・本番マスターにはかけない。前後コマを一切混ぜない。
    assert a.shape[:2]==(720,1280)
    return cv2.resize(cv2.GaussianBlur(a,(5,5),.50),(854,480),interpolation=cv2.INTER_LANCZOS4)


def deliver(row,folder,proxy):
    src=ingest(row,proxy)
    s,f=row['scene'],row['frame']
    dest=folder/f"{row['G']:04}.png"
    small=proxy and (not row['shoot'] or special(s,f))
    if row['emulsion']>0 or small or 'coexposure' in row:
        a=same_camera(picture(src),s,f)
        if small:a=reduce_preview(a)
        assert a.shape[:2]==((480,854) if proxy else (720,1280))
        if row['emulsion']>0:
            a=film.develop(a,film.clock(s,f))
        tmp=dest.with_suffix('.part.png')
        png(tmp,a)
        tmp.replace(dest)
        row['source']=sha(dest)
    else:
        if not dest.is_symlink():dest.symlink_to(os.path.relpath(src,folder))
        assert dest.resolve()==src
        row['source']=row['input_hash']
    return row


def sequence(stage,index):
    refs=before(stage)
    assert stage in ('B','C')
    proxy=stage=='B'
    out=book(stage,index)
    directory=out/'plates'
    directory.mkdir(parents=True,exist_ok=True)
    assert sha(ORIGINAL)==ORIGINAL_SHA
    takes={2:[S2,PROXY[2] if proxy else FULL2,crosswind.TAKES[proxy]],4:[S4],6:[p.name for p in cameras(S6)]}
    if proxy:
        for s in [4,6]:takes[s].append(PROXY[s])
    for scene,names in takes.items():
        for name in names:scripts(scene,name)
    for num,ident in SKY.items():
        config=read(VAULT/'scene01'/ident/'settings.json')
        assert config['scene']==num and config['shutter']==.5 and config['denoiser']=='OPENIMAGEDENOISE'
        assert all(sha(BASE/k)==v for k,v in config['scripts'].items())
    takes['bridge']=SKY
    rows=[]
    with ThreadPoolExecutor(max_workers=3)as workers:
        for row in workers.map(lambda r:deliver(r,directory,proxy),records(),buffersize=9):
            rows.append(row)
            if row['G']in OFFSETS:print('原画',row['scene'],row['G'],flush=True)
    assert len({r['source']for r in rows})==len(rows)==sum(LENGTHS)
    save(out/'order.json',rows)
    save(out/'print.json',dict(stage=stage,approvals=refs,source=ORIGINAL_SHA,lengths=LENGTHS,takes=takes,
        rows=sha(out/'order.json'),film=sha(SRC/'scene06/film.py'),clock=sha(HERE/'clockwork.py'),
        script=sha(Path(__file__)),previous=sum(not r['shoot'] for r in rows),
        processed=sum(r['emulsion']>0 for r in rows),fresh=sum(r['shoot'] for r in rows)))
    return rows


if __name__=='__main__':
    sequence(*sys.argv[1:])
