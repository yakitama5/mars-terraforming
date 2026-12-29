"""1回の撮影で書き出した画・設定・ログの対応を原画ごとに固定する。"""
import sys
from evidence import V4,V5,read,digest,GATE,output,reuse,source,Path,json


def audit(take):
    root=V5/take
    code=Path(__file__).resolve().parent
    cfg=read(root/'settings.json')
    identity=digest(root/'settings.json')
    for name,sha in cfg['scripts'].items():
        assert digest(code/name)==digest(root/name)==sha
    assert digest(V4/'scene02/motion01/stage.blend')==cfg['source']
    lines=(root/'cycles.log').read_text().splitlines()
    rows=[]
    device={}
    for i,line in enumerate(lines,1):
        if line.startswith('BEGIN_FRAME '):
            device=dict(begin=i)
        for t in ('Path tracing on:', 'Denoising on:'):
            if t in line:
                assert 'Apple M5 Pro' in line and '(Metal)' in line
                device[t]=i
        if not line.startswith(('SHOT ','REUSE ')):continue
        kind,num,*rest=line.split()
        f=int(num)
        path=root/f'frames/{f:04}.png'
        meta=path.with_suffix('.json')
        row=read(meta)
        assert row['sha256']==digest(path)
        assert row['source']==source(f)
        if kind=='SHOT':
            assert len(device)==3 and row['settings']==identity and not reuse(f)
            assert abs(float(rest[1])-source(f))<.0001
            assert row['seconds']==float(rest[0])
        else:
            assert digest(V4/f'scene02/final02/frames/{source(f):04}.png')==row['sha256']
        rows.append(dict(frame=f,kind=kind,sha256=row['sha256'],meta=digest(meta),seconds=row['seconds'],
                         source=source(f),log_line=i,metal=device if kind=='SHOT' else None))
    assert sorted(r['frame'] for r in rows)==sorted(map(output,GATE))
    paths=['settings.json','cycles.log','foot.json','mapping.json','trajectory.json','terminal.json']
    paths.extend(str(p.relative_to(root)) for p in sorted((root/'qa').glob('*')) if p.name!='audit.json')
    summary=dict(inputs={k:digest(root/k) for k in paths},total_s=sum(r['seconds'] for r in rows),frames=rows)
    (root/'qa/audit.json').write_text(json.dumps(summary,indent=2))
    print('AUDIT',len(rows),summary['total_s'],digest(root/'qa/audit.json'))


if __name__=='__main__':audit(sys.argv[1])
