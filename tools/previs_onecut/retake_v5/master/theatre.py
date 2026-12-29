"""完成品の目次、音の参照、同梱版、ブラウザとOSの実測を納品ファイルと照合。"""
from collections import Counter
from bundle import *


def menus():
    page=HTML.read_text()
    block=re.search(r'<script id="data" type="application/json">(.*?)</script>',page,re.S)[1]
    program=json.loads(block)
    assert program['marks']==list(OFFSETS) and program['oldMarks']==list(OLD_OFFSETS)
    assert program['match']==[round(r['old_G']) for r in records()]
    assert [s['a'] for s in program['scenes']]==[x+1 for x in OFFSETS[:-1]]
    assert [s['b'] for s in program['scenes']]==list(OFFSETS[1:])
    assert [s['frame'] for s in program['notes']]==[811,901,958,1048,1808,2290,2408,2339]
    assert [(s['a'],s['b'])for s in program['edits']]==[(g-14,g+15)for g in OFFSETS[1:-1]]
    assert set(program['urls'])=={'sfx','silent','old','pair'}
    urls=set(program['urls'].values())|set(re.findall(r'<a href="([^"]+)"',page))
    assert urls=={str(p.relative_to(MASTER)) for p in (SOUND,SILENT,PRIOR,CROSS,*SHEETS,CREDITS)}
    for key,file in dict(sfx=SOUND,silent=SILENT,old=PRIOR,pair=CROSS).items():
        assert MASTER/program['urls'][key]==file
    return program


def caption_check(program):
    info=read(MANIFEST)
    credits=CREDITS.read_text()
    entries=dict(re.findall(r'^(R\d+)  .+?  \(CC0\)\n(https://freesound.org/[^\n]+)',credits,re.M))
    text=re.findall(r'^(\d+)  (\d+:\d+:\d+)  G(\d+)  S(\d) F(\d+)  (.+?)  (R\d+(?:・R\d+)*)$',credits,re.M)
    cues=read(CUES)['cues']
    tags=set()
    for i,(cue,screen,row)in enumerate(zip(cues,program['sounds'],text,strict=True),1):
        g=cue['frame']
        s=chapter(g)
        n,tc,global_number,scene,frame,title,roots=row
        assert (int(n),int(global_number),int(scene),int(frame))==(i,g,s,g-OFFSETS[s-1])
        assert tuple(map(int,tc.split(':')))==((g-1)//1800,(g-1)//30%60,(g-1)%30)
        assert (screen['i'],screen['id'],screen['g'],screen['scene'])==(i,cue['cue_id'],g,s)
        assert title==screen['name']==cue['label'] and screen['volume']==cue['volume_db']
        assert screen['band']==[cue.get(key)for key in ('highpass_hz','lowpass_hz')]
        tags.update(roots.split('・'))
        assert {entries[k]for k in roots.split('・')}=={info[k]['source_url']for k in recordings(cue['cue_id'],info)}
    assert set(entries)==tags and credits.count('https://freesound.org/')==len(tags)
    return dict(sources=len(tags),cues=len(cues),chapters=dict(Counter(r['scene']for r in program['sounds'])))


def terminal(index):
    refs=before('E')
    folder=book('E',index)
    assert not (folder/'submission.json').exists()
    scope=menus()
    labels=caption_check(scope)
    state=read(folder/'room.json')
    archive=read(folder/'archive.json')
    assert refs==state['approvals']==archive['approvals']
    assert all(sha(HERE/file)==signature for file,signature in state['inputs'].items())
    assert state['html']==sha(HTML) and state['credits']==sha(CREDITS)
    unpack=read(folder/'unpacked/result.json')
    assert unpack['zip_sha256']==archive['sha256']
    assert unpack['files']=={k:v['sha256']for k,v in archive['files'].items()}
    for k in ['silent','sfx']:
        test=read(folder/f'play-{k}.json')
        assert test['frames']==sum(LENGTHS) and test['sha256']==state['movies'][k]
    native=read(folder/'native.json')
    assert [r['name']for r in native]==[SILENT.name,SOUND.name]
    assert native[0]['raster_digest']==native[1]['raster_digest']
    assert all(r['count']==r['unique']==sum(LENGTHS)and r['fps']==FPS for r in native)
    assert 'audio'not in native[0] and native[1]['audio']['pcm_frames']==sum(LENGTHS)*1600
    assert native[1]['audio']['clipped']==0 and native[1]['audio']['pcm_start']==0
    for kind in ('ui','unpacked'):
        report=read(folder/kind/'browser.json')
        assert report['archive']==(kind=='unpacked')and not report['errors']
        assert report['html']==state['html'] and not report['trial']
        tests={r['name']:r['data']for r in report['tests']}
        assert tests['complete']['headless'] and 'error' not in tests
        assert tests['SE']==[r['g']for r in scope['sounds']]
        assert tests['scenes']==[r['a']for r in scope['scenes']]
        assert tests['SE-by-chapter']==[labels['chapters'][i]for i in range(1,8)]
    system=read(folder/'ui/webkit.json')
    assert system['soundCount']==labels['cues'] and system['overflow']<=0 and system['start']>0
    assert [r['frame']for r in system['seeks'][:8]]==[r['frame']for r in scope['notes']]
    assert [r['mode']for r in system['seeks'][8:]]==['silent','old','pair','sfx']
    spans=read(folder/'ui/edges.json')
    assert spans['html']==state['html'] and spans['complete'] and not spans['errors']
    assert len(spans['first'])==5 and all(r['display']['g']==r['ui']==1 for r in spans['first'])
    assert spans['original']['presented']==sum(BEFORE) and spans['original']['drift']==0
    assert spans['loop']==[OFFSETS[5]-14+i%30 for i in range(61)]
    for edge,expected in zip(spans['edges'],scope['edits'],strict=True):
        assert not edge['outside']
        assert [r['g']for r in edge['frames']]==list(range(expected['a'],expected['b']+1))
    shows=read(folder/'ui/projection.json')
    assert [r['mode']for r in shows]==['sfx','silent','pair']
    for show in shows:
        assert not show['errors'] and not show['waiting'] and not show['backwards']
        assert show['sha256']==state['movies'][show['mode']] and show['html']==state['html']
        assert show['quality']['corruptedVideoFrames']==show['quality']['droppedVideoFrames']==0
        assert show['quality']['totalVideoFrames']==sum(LENGTHS)
        raw=read(folder/('ui/clock-'+show['mode']+'.json'))
        assert raw['summary']==show
        assert [r['g']for r in raw['frames']]==list(range(1,sum(LENGTHS)+1))
    scripts={f:sha(HERE/f) for f in ('theatre.py','screen.cjs','room_test.cjs','web.swift','native.swift',
                                    'check_unpack.py','boundary_test.cjs')}
    save(folder/'inspection.json',dict(**labels,approvals=refs,html=state['html'],package=archive['sha256'],
            native=native,web=shows,boundaries=6,original=spans['original'],measurements=scripts))
    print(labels)


if __name__=='__main__':terminal(*sys.argv[1:])
