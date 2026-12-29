"""試写ページ、全参照先、Chrome 操作・提示記録、AVFoundation の結果を確定する。"""
import json
from screening import A, OUT, MASTER, FILM, HERE, sha, read, FINAL
from assemble import save


def main():
    html = A/'Dear_Mars_review_v4.html'
    assert sha(FINAL)==FILM
    control = read(OUT/'controls.json')
    playback = read(OUT/'playback.json')
    av = read(OUT/'av.json')
    for test in (control,playback):
        assert test['ok'] and test['html']==sha(html) and not test['errors']
    assert av['count']==av['unique']==3235 and av['last_pts']==107.8
    assert playback['tests'][0][1]['shown']==3235
    text = html.read_text()
    info,_ = json.JSONDecoder().raw_decode(text.split('const data=',1)[1])
    assert 'study_only' not in text
    panels = info['panels']
    assert len(panels)==17 and len(info['cuts'])==31
    assert (panels[10]['start'],panels[10]['end'])==(2295,2735)
    files = {info['film'],info['poster'],'Dear_Mars_credits_v4.txt'}
    for p in panels:
        files.add(p['thumb'])
        for item in p['details']:
            assert p['start']<=item['g']<=p['end']
            files.add(item['path'])
        if p['extra']:
            files.add(p['extra'])
    for row in info['cuts']:
        files.update(row[k]for k in ('v4','v3','sheet','thumb'))
    checks = {f:sha(A/f)for f in sorted(files)}
    assert control['tests'][0]==['links',len(checks)]
    proof = read(MASTER/'verification.json')
    for name,value in checks.items():
        if name.startswith('master/01/'):
            assert proof['results'][name.removeprefix('master/01/')]==value
    tests = control['tests']
    segments = [v for key,v in tests if key=='segment']
    assert [(i,g)for i,g,_ in segments]==list(enumerate(p['start']for p in panels))
    loops = [v for key,v in tests if key=='loop']
    assert len(loops)==6
    for p,sequence in zip(panels[11:],loops,strict=True):
        assert sequence[0]==p['start'] and sequence[-1]in range(p['start'],p['end']+1)
        assert p['end'] in sequence and sequence.count(p['start'])>=2
    assert [n for k,n in tests if k=='focus' and isinstance(n,int)]==[len(p['details'])for p in panels[8:11]]
    outputs = ['controls.json','playback.json','presentation.json','av.json','desktop.png','mobile.png',
               'narrow.png','landscape.png','touch.png','viewer.png','boundary.png','focus.png']
    source = ['screening.py','screening.html','screening.css','screening.js','screening_av.swift',
              'screening_test.cjs','screening_check.py','screening01.md']
    save(OUT/'proof.json',dict(html=sha(html),assets=checks,sources={k:sha(HERE/k)for k in source},
         tests={k:sha(OUT/k)for k in outputs}))
    print('照合済み',sha(html),'参照数',len(checks))


if __name__=='__main__':
    main()
