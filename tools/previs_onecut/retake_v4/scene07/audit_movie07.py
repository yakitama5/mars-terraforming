"""撮影台帳、試写・本番の復号、境界、実測および図版の証拠索引。"""
from stream07 import *
from collections import Counter
def limits(series):
    points=[(float(v),int(f))for f,v in series if v is not None]
    if not points:return None
    return dict(n=len(points),min=min(points),max=max(points),mean=np.mean([p[0]for p in points]))
def interval(rows,start,end):
    return [p for p in rows if start<=p['f']<=end]
def regress(folder):
    qa=folder/'qa';data=read(qa/'screen.json')
    record={}
    for key in ['frames','decoded']:
        results=record[key]={}
        vals=read(qa/f'image_{key}.json')
        assert len(vals)==560
        for x,z in zip(vals,data,strict=True):
            assert abs(x['mean']-z[key]['mean'])<1e-5 and x['f']==z['f']
        results['white']=limits((p['f'],p[key]['white'])for p in data)
        results['plate']=limits((p['f'],p[key]['mean'])for p in interval(data,203,214))
        results['glint']=data[205][key]
        for target in ('aperture','central','inside'):
            out=interval(vals,135,161)
            results[target]={}
            for method in ('current','old'):
                v=np.diff([p[target][method]for p in out])
                results[target][method]=limits(zip(range(136,162),abs(v)))
        measured=[(p['f'],p[key]['title'])for p in interval(data,474,545)]
        results['registration']=dict(shifted=[[f,q['x'],q['y']]for f,q in measured if q['x']or q['y']],
              correlation=limits((f,q['corr'])for f,q in measured))
        results['glyph']={r['f']:r[key]['box']for r in data if 'box'in r[key]}
        samples=interval(data,533,560)
        fade=[p[key]['mean']for p in samples]
        results['tail']=dict(strict=bool(np.all(np.diff(fade)<0.)),values=[[r['f'],r[key]['mean'],r[key]['peak'],r[key]['rgb_max']]for r in samples])
        results['onset']=[next(p['f']for p in data if 'exhaust'in p[key]and p[key]['exhaust'][j]is not None)for j in range(3)]
        series=interval(data,301,540)
        assert all(len(p[key]['exhaust'])==3 and all(q for q in p[key]['exhaust'])for p in series)
        results['jets']={field:[limits((p['f'],p[key]['exhaust'][j][field])for p in series)for j in range(3)]for field in ['hot','body','tail','bluish']}
        stars=read(qa/f'stars_{key}.json')
        covered=[p for p in stars if p['n']>5]
        results['stars']=dict(pairs=len(stars),n=sum(p['n']for p in stars),p95=limits((p['a'],p['aperture_abs'][1])for p in covered),
                      peak=max(covered,key=lambda p:p['peak_abs'][2]))
        results['cuts']={}
        for a,b in [(1,97),(98,184),(185,259),(260,328),(329,458),(459,560)]:
            seq=interval(data,max(a,2),b)
            results['cuts'][a]=dict(end=b,step=limits((p['f'],p[key]['step']['delta'])for p in seq),
                          global_mean_change=limits((p['f'],abs(p[key]['step']['mean']))for p in seq),
                          tile=limits((p['f'],p[key]['step']['peak']['maximum'])for p in seq))
    comparison=read(qa/'ledger.json')['repeated']
    record['replicate']=dict(n=len(comparison),mae=limits((f,r['luma']['mae'])for f,r in comparison.items()),
            tile=limits((f,r['tile20']['maximum'])for f,r in comparison.items()))
    nozzle=read(qa/'nozzle.json')
    record['cross']=limits((p['f'],p['clear']['peak'])for p in nozzle if 'clear'in p)
    record['coherent']=limits((p['f'],p['coherent']['peak'])for p in nozzle if 'coherent'in p)
    record['error']={k:limits((p['f'],p['decoded']['error'][k])for p in data)for k in ('bias','mae')}
    dump(qa/'results.json',record)
    print('SPRITE',record['decoded']['registration'],'TAIL',record['decoded']['tail']['values'][-2:],flush=True)
    return record
def validate(folder):
    qa=folder/'qa'
    results=regress(folder)
    info=read(folder/'movie.json')
    ledger=read(qa/'ledger.json')
    capture=read(qa/'capture.json')
    previous=read(folder/'approval.json')
    assert sha(qa/'capture.json')==info['capture_sha256']==ledger['capture']
    assert sha(folder/info['mp4'])==info['sha256'] and sha(qa/'decoded.json')==info['decode_sha256']
    assert sha(qa/'actual.json')==ledger['actual']
    decoded=read(qa/'decoded.json')
    sent=0
    for name,r in capture['frames'].items():
        assert sha(folder/name)==r['sha256']and sha((folder/name).with_suffix('.json'))==r['json']
        assert r['repeat_eval']and r['oidn'] and all('Metal'in s and 'Apple M5 Pro'in s for q in r['gpu'].values()for s in q)
        sent+=len(r['sent'])
    keys=read(qa/'keys.json')
    edge=read(qa/'edge.json')
    assert sha(qa/edge['file'])==edge['sha256']
    assert [p['G']for p in edge['rows']]==list(range(2661,2691))
    for r in edge['rows']:assert r['normalized']==r['md5']==r['input_yuv']
    for f,p in enumerate(decoded,1):
        assert sha(folder/f'decoded/{f-1:04}.png')==p['png']
        assert p['source']==capture['frames'][f'frames/{f:04}.png']['sha256']
        assert p['pts']==(f-1)*decoded[1]['pts']and p['time_s']==(f-1)/30
    assert len(set(p['md5']for p in decoded))==len(set(p['rgb_sha256']for p in decoded))==560
    for k,n in [('decode',560),('edge',30)]:
        a=read(qa/f'{k}_timed.json');assert a['source']==(info['sha256']if k=='decode'else edge['sha256'])and a['frames']==n
        lines=lambda tag:[l for l in (qa/(tag+'.framemd5')).read_text().splitlines()if not l.startswith('#')]
        assert lines(k)==lines(k+'_timed')
    sources=signature(*SRC7.glob('*.py'),SRC7/'design.md',SRC7/'still01.md',SRC6/'extension.md',SRC6/'review.json',CACHE/'input.json',BASE/'retake_v4/movie.py',
        SRC6/'stream06.py',SRC6/'grade06.py',SRC6/'gate06.py',SRC6.parent/'scene05/projection05.py',SRC6.parent/'scene05/edge05.py')
    if dims(folder)[1]==480:
        sources.update(signature(*[p for p in BALANCE.rglob('*')if p.is_file()]))
    files=signature(*[p for p in folder.rglob('*')if p.is_file()and p!=qa/'validation.json'])
    out=dict(verified=len(capture['frames']),lights=ledger['lights'],passes=sent,source=sources,evidence=files,movie=info,
             timing={k:read(qa/f'{k}_timed.json')['seconds']for k in ['decode','edge']},camera=ledger['errors'],approval=sha(folder/'approval.json'),
             start=2676,end=3235,keys=keys,reference_only=0,boundary=sha(qa/'boundary.mp4'),previous=previous['accept']['scene06_previews'if dims(folder)[1]==480 else 'scene06_finals']['take'],
             actual=ledger['actual'],repeat=results['replicate'],viewer='FFmpegの等速読出し。有人の連続試聴と監督採否は未実施。')
    dump(qa/'validation.json',out)
    print('VALIDATED',len(files),sent,out['timing'],out['movie'],sha(qa/'validation.json'))
if __name__=='__main__':validate(CACHE/sys.argv[1])
