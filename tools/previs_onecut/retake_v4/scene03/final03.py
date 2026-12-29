"""静止01dの照合済み原画を受けて本番の撮影記録と復号、境界、引渡しを検査する。"""
from receipt03 import *
from join03 import stats,Image,tile
import numpy as np
import project03,join03,screen03,cast03,local03,optical03,verify_film03

TESTS=CACHE/'final01_tests'
QA=DEST/'qa'

def capture(take):
    assert take==DEST
    snapshot(300)
    cache=proof()
    assert cache==read(take/'receipt.json')['records']
    assert sha(take/'settings.json')==sha(APPROVED/'settings.json')
    for k in ('settings','shared'):
        assert sha(CHECK/(k+'.json'))==sha(take/(k+'.json'))==sha(APPROVED/(k+'.json'))
    new=process(take/'still03.log',take,{'frames','zero'})
    rows=sorted(cache+new,key=lambda x:x['f'])
    assert [r['f']for r in rows]==list(range(COUNT+1))
    assert len(cache)==90 and len(new)==211
    assert len({r['sha256']for r in rows})==301
    repeat=process(CHECK/'still03.log',CHECK,{'frames'})
    assert [r['f']for r in repeat]==[300,296,240,196,124,98,55,22,3,0]
    comparison=[]
    for a in rows:
        p=take/a['group']/f"{a['f']:04}.png"
        assert sha(p)==a['sha256'] and sha(p.with_suffix('.json'))==a['metadata_sha']
        with Image.open(p)as im:
            assert im.size==(1280,720)
            im.verify()
    for a in repeat:
        b=rows[a['f']]
        p=CHECK/'frames'/f"{a['f']:04}.png"
        q=take/b['group']/p.name
        main=Image.open(q).convert('RGB')
        comparison_shot=Image.open(p).convert('RGB')
        d=stats(main,comparison_shot)
        assert d['mae']<.12 and abs(d['bias'])<.01 and d['region_max']<.2,d
        for k in ('camera','lamps','sea','sky','grass','grain','glare','min_samples','samples','threshold','settings'):
            assert read(p.with_suffix('.json'))[k]==read(q.with_suffix('.json'))[k],k
        comparison.append(dict(source=b,independent=a,summary=d))
        delta=Image.fromarray(np.clip(abs(np.array(main,int)-np.array(comparison_shot,int))*16,0,255).astype('uint8'))
        tile(QA/f'repeat_{a["f"]:03}.png',f'F{a["f"]}　再起動し逆順で撮影　表示差は16倍',
               [('production',main),('independent',comparison_shot),('difference',delta)],3,560,315)
    dump(QA/'repeat.json',dict(samples=comparison,log=sha(CHECK/'still03.log')))
    assert 'BEGIN_FRAME frames 32' in (take/'still03.log').read_text()
    old=read(take/'resume.json')
    with (take/'still03.log').open('rb')as f:
        f.seek(old['log_prefix'])
        resumed=f.read().decode()
    assert 'BEGIN_FRAME zero' not in resumed
    assert 'BEGIN_FRAME frames 32' in resumed and 'BEGIN_FRAME frames 31\n' not in resumed
    actual=[r['f']for r in new if r['f']>0]
    spent=sum(r['seconds']for r in new if r['f']>0)
    total=sum(r['seconds']for r in rows[1:])
    summary=dict(recorded=301,shots=300,unique=300,cached=90,direct=210,elapsed_seconds=total,mean_seconds=total/300,
           peak_bytes=max(r['peak_bytes']for r in rows),cached_s=total-spent,active_s=spent,
           restored=list(range(32)),new_frames=actual,new_zero_s=new[0]['seconds'],repeat_s=sum(r['seconds']for r in repeat),
           direct_mean=spent/210,repeat_max=max(q['summary']['mae']for q in comparison))
    dump(QA/'capture.json',dict(summary=summary,settings=sha(take/'settings.json'),log=sha(take/'still03.log'),receipt=sha(take/'receipt.json'),
          resume=sha(take/'resume.json'),still_log=sha(APPROVED/'still03.log'),records=rows))
    print('CAPTURE',{k:v for k,v in summary.items() if not isinstance(v,list)},flush=True)

def controls():
    assert sha(TESTS/'settings.json')==sha(APPROVED/'settings.json')
    allowed=('clear_moon','clear_sky','no_orb','no_ground','ground','no_sea')
    base=process(APPROVED/'still03.log',APPROVED,allowed)
    for r in base:
        sub=TESTS/r['group']
        sub.mkdir(exist_ok=True)
        for suffix in ('png','json'):
            name=f"{r['f']:04}.{suffix}"
            copy_once(APPROVED/r['group']/name,sub/name)
    new=process(TESTS/'transfer03.log',TESTS,['no_orb'])
    assert [r['f']for r in new]==[196,240]
    assert all(read(TESTS/f"no_orb/{r['f']:04}.json")['code']==sha(LOCAL/'transfer03.py')for r in new)
    results=[]
    for r in base:
        if r['group'] in ('no_ground','ground','no_sea'):
            p=f"{r['f']:04}.png"
            d=abs(screen03.luma(Image.open(TESTS/r['group']/p))-screen03.luma(Image.open(DEST/'frames'/p)))
            results.append(dict(group=r['group'],f=r['f'],mae=float(d.mean()),peak=float(d.max()),bottom=int((d[-32:]>5).sum())))
    dump(QA/'control.json',dict(cached=base,extra=new,log=sha(TESTS/'transfer03.log'),switch=results))
    optical03.analyze(DEST)

def film():
    project03.capture=capture
    project03.record(DEST)
    project03.decoded(DEST)
    project03.edge(DEST)

def inspect():
    def labelled(path,title,*args):
        return tile(path,title.replace('試写全コマ','本番全コマ').replace('直前の試写末尾','直前の本番末尾').replace(
            '試写復号','本番復号').replace('同一標本・元の補間','承認静止・次時刻F1'),*args)
    join03.tile=screen03.tile=labelled
    join03.draw(DEST)
    join03.zero(DEST)
    screen03.frames(DEST)
    screen03.end_motion(DEST)
    screen03.contact(DEST)
    cast03.tracks(DEST)
    local03.detail(DEST)
    controls()
    from check_trial03 import compare
    compare(DEST)

def package():
    from outgoing03 import deliver
    deliver(DEST,TESTS)
    def final_save(path,data):
        if path.name=='validation.json':
            data['limitations']=['有人通覧・他機種・実際の窓との接続未実施','転写の再撮影は同一光路で別時計の検査']
            files=[DEST/'handoff.json',DEST/'camera.json',DEST/'resume.json',DEST/'receipt.json',LOCAL/'final01.sh',
               TESTS/'shift.json',TESTS/'track.json',TESTS/'transfer03.log',TESTS/'probe/0000.json',TESTS/'probe/0000.png',
               APPROVED/'still03.log',CHECK/'still03.log',TRIAL/'movie.json',TRIAL/'qa/validation.json']
            data['files'].update({str(p.relative_to(BASE)):sha(p)for p in files})
            data['domains']['clips']=2
            data['domains']['sample_repeats']=10
            data['domains']['transferred']=1
            data['handoff_sha256']=sha(DEST/'handoff.json')
        dump(path,data)
    verify_film03.dump=final_save
    verify_film03.verify_movie(DEST)

if __name__=='__main__':
    for stage in (sys.argv[1:] or ['film','inspect','package']):
        {'film':film,'inspect':inspect,'package':package}[stage]()
