"""通し版の独立シーク・リンク・見本・記録の整合を確認する。"""
import re
from pathlib import Path
from PIL import Image
from assemble import (A, FINAL, ROOT, SRC, COUNTS, VIDEO, run, sha, digest, read, save, trial)


def verify(out):
    folder = SRC/'master'
    master = sha(FINAL)
    assembly = read(out/'assembly.json')
    assert master==assembly['sha256']==sha(out/'assembly.mp4')
    assert sha(folder/'assemble.py')==assembly['script']
    assert assembly['sha256_vcl']==assembly['joint']
    with FINAL.open('rb') as f:
        header = f.read(2**20)
        assert 0<header.index(b'moov')<header.index(b'mdat')
    rows = read(out/'frames.json')
    assert len(rows)==3235 and all(r['G']==k+1 and r['k']==k for k,r in enumerate(rows))
    restart = []
    for row in rows:
        if row['frame']==1:
            assert row['key']
        if not row['key']:
            continue
        k = row['k']
        cmd = [*VIDEO,'-ss',f'{k/30:.9f}','-i',FINAL,'-frames:v','1','-pix_fmt','yuv420p','-f','rawvideo','-']
        assert digest(run(cmd))==row['yuv_sha256'],k
        restart.append(dict(G=k+1,yuv=row['yuv_sha256'],command=cmd))
    assert len(restart)==17
    proofs = {}
    for i in range(1,9):
        log = read(out/f'timed{i}.json')
        assert 'progress=end'in log['progress']
        proofs[f'timed{i}']=log['elapsed']
    cost = read(out/'cost.json')
    assert cost['master']==master and sum(s['frame_count']for s in cost['scenes'])==3235
    assert sum(s[k]['paths']for s in cost['scenes']for k in ('cached','new'))==3544
    layout = read(out/'cuts.json')
    assert layout['v4']==master and [t['cut']for t in layout['cuts']]==list(range(1,32))
    for t in layout['cuts']:
        for name in ['v3','v4']:
            assert sha(out/t[name])==t[name+'_sha']
        assert digest(Image.open(out/t['v4']).tobytes())==rows[t['G']-1]['rgb_sha256']
    for i in range(1,7):
        b = sum(COUNTS[:i])
        sub = out/f'{i}{i+1}'
        clip = read(sub/'clip.json')
        assert sha(sub/'boundary.mp4')==clip['sha256'] and clip['master']==master
        assert [r['G']for r in clip['frames']]==list(range(b-14,b+16))
        for r in clip['frames']:
            assert digest(Image.open(sub/f"G{r['G']}.png").tobytes())==rows[r['G']-1]['rgb_sha256']
        graph = read(sub/'motion.json')
        for p,h in graph['inputs'].items():
            assert sha(A/p)==h
        assert graph['G']==b
        if i>1:
            assert not any(graph['checks']['delta'].values())
            assert graph['summary'][0]['v']['low']>0
        else:
            assert graph['checks']['exception']=='match_cut'
    linked = {}
    for p in (folder/'focus.md',folder/'final01.md'):
        for href in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if href.startswith('https:'):
                continue
            path = (folder/href.partition('#')[0]).resolve()
            if path==out/"verification.json":
                continue
            assert path.exists(),path
            if path.is_file():
                linked[str(path.relative_to(ROOT.parents[1]))]=sha(path)
    files = {str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*'))
             if p.is_file() and p.suffix in ('.json','.png','.mp4','.txt')
             and p.name not in ('verification.json','overview_check.png','selection.png')}
    sources = {p.name:sha(p) for p in sorted(folder.iterdir())
               if p.name in ('assemble.py','ledger.py','motion.py','evidence.py','verify.py','final01.md','focus.md')}
    save(out/'verification.json',dict(master=master,size=FINAL.stat().st_size,restart=restart,
         timed=proofs,links=linked,results=files,sources=sources))
    print('照合済み',master,len(restart),'IDR',len(linked),'参照',len(files),'ファイル')


if __name__=='__main__':
    verify(trial())
