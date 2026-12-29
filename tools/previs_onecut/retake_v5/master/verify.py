"""独立判定後に、各回の提出物と実物が今も一致することを読み取り専用で確認する。"""
from printing import *


def reviewed(gate,index):
    stem=gate+index
    note=ALBUM/f'{stem}.md'
    md=note.read_text()
    cuts=re.findall(r'^CUT (\d\d): (PASS|FAIL|BLOCKED)\s*\|.+$',md,re.M)
    n=REVIEW_ITEMS[gate]
    assert [k for k,_ in cuts]==[f'{i:02}' for i in range(1,n+1)],note
    yes=sum(status=='PASS' for _,status in cuts)
    result='PASS' if yes==n else 'FAIL'
    verdicts=re.findall(r'^VERDICT: PASS\s+(\d+)\s*/\s*(\d+)\s+Gate ([A-E]) (PASS|FAIL)$',md,re.M)
    assert verdicts==[(str(yes),str(n),gate,result)],note
    wd=book(gate,index)
    source=wd/'submission.json'
    assert f'/{gate}/{index}/submission.json) `{sha(source)}`' in md,note
    contents=read(source)
    assert contents['stage']==gate and contents['attempt']==index
    assert contents['original']==ORIGINAL_SHA and contents['queue']['maximum_simultaneous']==1
    assert contents['files']
    for rel,digest in contents['files'].items():
        cur=wd/rel
        assert cur.resolve().is_relative_to(wd) and cur.is_file() and sha(cur)==digest,cur
    print(stem,result,f'{yes}/{n}','資料',len(contents['files']),'件',sha(source),flush=True)
    return contents


def published(gate,wd):
    if gate not in ('D','E'):return
    data=read(wd/'masters.json')
    for path,key in [(SILENT,'silent'),(SOUND,'sfx')]:
        assert sha(path)==data[key]['sha256']
    assert data['silent']['video']==data['sfx']['video']
    assert data['silent']['yuv_sha256']==data['sfx']['yuv_sha256']
    assert data['manifest']==sha(SRC/'audio/sfx_cache/sfx_manifest.json')
    assert data['cues']==sha(SRC/'audio/audio_cues_v5.json')
    if gate=='D':
        recovery=read(wd/'recovery.json')
        assert recovery['movie']==data['sfx']['sha256']
        assert recovery['events']==data['number_of_cues']
        for rel,digest in recovery['inputs'].items():
            if rel.endswith(('.py','.json','.txt')):
                assert sha(SRC/'audio'/rel)==digest,rel
        cache=SRC/'audio/sfx_cache'
        table=read(cache/'sfx_manifest.json')
        assert len(table)==recovery['total']
        for row in table.values():
            path=cache/(row['cache_key']+'.wav')
            assert path.is_file() and sha(path)==row['sha256'],path
        assert read(wd/'sound/audit.json')==read(wd/'studio/audit.json')==[]
    if gate=='E':
        archive=read(wd/'archive.json')
        package=VAULT/archive['name']
        assert sha(package)==archive['sha256']
        for name,info in archive['files'].items():
            path=MASTER/Path(name).relative_to(package.stem)
            assert path.stat().st_size==info['size'] and sha(path)==info['sha256'],path


def verify(last):
    assert last in REVIEW_ITEMS and sha(ORIGINAL)==ORIGINAL_SHA
    refs={}
    for gate in REVIEW_ITEMS:
        note=pass_record(gate)
        for i in range(1,int(note.stem[1:])+1):
            contents=reviewed(gate,f'{i:02}')
            assert contents['previous']==refs and tuple(contents['records'])==LENGTHS
        published(gate,book(gate,note.stem[1:]))
        refs[gate]=sha(note)
        if gate==last:break
    return refs


if __name__=='__main__':verify(sys.argv[1])
