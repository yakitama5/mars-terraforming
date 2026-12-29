"""閲覧02の変化範囲、実ブラウザ・純正復号、ZIP、再現用の版をまとめる。"""
from pathlib import Path
import re
import subprocess
import sys
import numpy as np
from PIL import __version__ as pillow
from package02 import (A, FINAL, MASTER, MOVIE, OUT, QA, PAGE, CREDIT, ZIP, PREV,
                       FILM, EXPECTED, TOP, sha, read, save, media, payload)
from assemble import FF, PROBE, run

HERE = Path(__file__).resolve().parent


def apple():
    left,right = (read(QA/f'av{i}.json') for i in (1,2))
    for report,p,h in [(left,FINAL,FILM),(right,MOVIE,EXPECTED)]:
        assert report['file_sha256']==h and Path(report['path'])==p
        assert report['count']==report['unique']==len(report['frames'])==len(report['pts'])==3235
        assert all(v*30==k*scale for k,(v,scale) in enumerate(report['pts']))
        assert report['size']==[1280,720] and report['pixel_format']=='420v'
    assert left['pts']==right['pts'] and left['frames']==right['frames']
    return dict(pixels=3235,pts=3235,os=right['os'],seconds=[r['elapsed_s']for r in (left,right)])


def browser():
    summary={}
    package = read(QA/'package.json')
    current = payload((OUT/PAGE).read_text())
    assert set(package['assets'])==media(current)|{PAGE}
    assert all(sha(OUT/n)==h for n,h in package['assets'].items())
    for mode in ('controls','playback','archive'):
        x=read(QA/f'chrome_{mode}.json')
        base = OUT if mode!='archive' else QA/'unpacked'/TOP
        assert x['ok'] and not x['errors'] and Path(x['movie'])==base/MOVIE.name
        assert x['sha256']==EXPECTED and x['html']==sha(OUT/PAGE)
        assert x['url']==(base/PAGE).as_uri() and x['videoURL']==(base/MOVIE.name).as_uri()
        tests=x['tests']
        if mode=='controls':
            segments = [v for k,v in tests if k=='segment']
            assert [(i,g) for i,g,t in segments]==list(enumerate(p['start']for p in current['panels']))
            assert [v for k,v in tests if k=='focus' and isinstance(v,int)]==[8,10,12]
            assert ['cuts',31]in tests
            loops = [v for k,v in tests if k=='loop']
            for p,values in zip(current['panels'][11:],loops,strict=True):
                assert values[:31]==[*range(p['start'],p['end']+1),p['start']],values
            assert ['quarter',list(range(2661,2691))]in tests
        if mode=='playback':
            stats=tests[0][1]
            rows=read(QA/'presentation.json')
            assert [r['f'] for r in rows]==list(range(1,3236))
            assert stats['dropped']==0 and stats['total']==3235 and not stats['missing']
            assert [r['g']for r in rows]==list(range(1,3236))
            assert all(abs(r['pts']-(r['g']-1)/30)<1e-5 for r in rows)
        else:
            assert ['links',163]in tests
        summary[mode]=dict(file=x['file'],movie=x['movie'],version=x['version'],seeks=len(x.get('seek',[])))
    return summary


def main():
    av=apple()
    chrome=browser()
    transfer = read(QA/'level.json')
    assert transfer['restored']==sha(FINAL)==sha(MASTER/'assembly.mp4')==FILM
    assert transfer['target']['sha256']==sha(MOVIE)==EXPECTED
    assert sha(A/PAGE)==read(PREV)['html']
    assert sha(A/CREDIT)==read(PREV)['assets'][CREDIT]
    assert sha(QA/'timed.sha256')==read(QA/'timed.json')['sha']
    package=read(QA/'package.json')
    archive=read(QA/'archive.json')
    assert sha(ZIP)==archive['sha256'] and sha(QA/'package.json')==archive['package_sha']
    assert archive['members']==package['assets']
    assert package['source_proof']==sha(PREV)
    assert all(sha(Path(archive['extracted'])/k)==h for k,h in archive['members'].items())
    timing=read(QA/'timed.json')
    assert timing['counts']==[3235,3235] and timing['movie']==EXPECTED
    source = ['level02.py','package02.py','tests02.py','certify02.py','final02.md','level_design.md',
              'assemble.py','screening.py','screening_test.cjs','screening_av.swift']
    tests = ['level.json','movie.json','timed.json','timed.sha256','package.json','archive.json','test_sources.json',
             'chrome.cjs','chrome_controls.json','chrome_playback.json','chrome_archive.json','presentation.json',
             'av.swift','av1.json','av2.json','desktop.png','mobile.png','narrow.png','landscape.png','focus.png',
             'boundary.png','viewer.png','touch.png','unpacked.png']
    earlier=QA/'previous'
    if earlier.exists():
        tests.extend(['previous/'+name for name in ('chrome.cjs','chrome_playback.json','test_sources.json','presentation.json')])
        assert sha(earlier/'chrome.cjs')==read(earlier/'test_sources.json')['chrome.cjs']
    for k,h in read(QA/'test_sources.json').items():
        assert sha(QA/k)==h
    for link in re.findall(r'\]\(([^)]+)\)',(HERE/'final02.md').read_text()):
        if link.startswith('https:'):
            continue
        p=(HERE/link.split('#')[0]).resolve()
        assert p==QA/'proof.json' or p.exists(),p
    files = [FINAL,A/PAGE,A/CREDIT,MASTER/'assembly.mp4',MASTER/'verification.json',PREV,
             MOVIE,OUT/PAGE,OUT/CREDIT,ZIP]
    save(QA/'proof.json',dict(files={str(p):sha(p)for p in files},av=av,chrome=chrome,
        software=dict(python=sys.version,numpy=np.__version__,pillow=pillow,ffmpeg=FF,ffprobe=PROBE,
                      ffmpeg_version=timing['ffmpeg'],ffprobe_version=timing['ffprobe'],
                      swift=run(['swift','--version']).decode().strip(),
                      node=run(['node','--version']).decode().strip(),
                      playwright=run(['node','-p','require("playwright/package.json").version']).decode().strip()),
        commands=(HERE/'final02.md').read_text().split('```bash')[1].split('```')[0],
        sources={k:sha(HERE/k)for k in source},results={k:sha(QA/k)for k in tests}))
    print('照合完了',sha(QA/'proof.json'))


if __name__=='__main__':
    main()
