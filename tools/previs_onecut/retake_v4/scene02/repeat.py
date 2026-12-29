"""静止採用候補の照明・カメラ・表示差の再起動検査。前テイクの画は基準外。"""
from illumination import *

SEQUENCES={'a':[341,694,341,694],'b':[341,694,341,694],'c':[694,341,694,341],'d':[341],'e':[694],
    'edges':[756,735,732,722,721,720,719,718,705,665,660,620,590,554,551,541,490,354,347,306,292,249,214]}


def sample(path,f):
    return path/f'{f:04}.png'


def check_state(a,b):
    def meta(p):return read(p.with_suffix('.json'))
    x,y=meta(a),meta(b)
    assert x['frame']==y['frame']
    for k in ('camera','samples','min_samples','threshold','motion_blur','field_block','layer_counts','lighting'):
        assert x[k]==y[k],(k,a,b)
    for p,q in ((a,x),(b,y)):assert digest(p)==q['sha256']


def difference(qa,f,paths):
    ref=paths[0]
    im=load(ref)
    panels=[]
    peak=0.
    for item in paths[1:]:
        diff=abs(load(item)-im)
        score=abs(luma(load(item))-luma(im)).mean()
        display=Image.fromarray(np.clip(diff*5,0,255).astype('uint8'))
        panels.append((item.parent.parent.name+'/'+item.parent.name+f'   {score:.4f}',display))
        if score>=peak:
            largest=display
            peak=score
    largest.save(qa/f'delta5_{f}.png')
    montage(qa/f'repeat_{f}.png',f'F{f} ／ 表示RGB差分を5倍、数値は8bit表示輝度MAE。',panels,576,324,2)


def audit(folder):
    qa=folder/'qa'
    qa.mkdir(exist_ok=True)
    report=gather('chosen')
    controls={}
    for key,seq in SEQUENCES.items():
        base=BASE/('chosen_'+key)
        cfg=read(base/'settings.json')
        assert not cfg['light_tree'] and not cfg['persistent']
        assert cfg==read(folder/'settings.json')
        assert [r['frame']for r in report['captures'][base.name]['frames']]==seq
        for i,f in enumerate(seq):
            path=sample(base/f'take{i:02}',f)
            controls.setdefault(f,[]).append(path)
            for ext in ('.before.json','.after.json'):
                item=read(path.with_suffix(ext))
                assert not item['cache'] and not item['tree'] and item['seed']==cfg['seed'] and item['frame']==f
    checks=[]
    witness=[]
    for f,paths in controls.items():
        dest=sample(folder/'keys',f)
        for p in paths:check_state(dest,p)
        checks.append(matrix(paths[0],dest,f))
        witness.append(f)
        if f in (341,694):
            difference(qa,f,[*paths,dest])
            for i in range(1,len(paths)):
                checks.append(matrix(paths[0],paths[i],f))
    for p in sorted((BASE/'proof_a').glob('take*/*.png')):
        f=int(p.stem)
        dest=sample(folder/'keys',f)
        check_state(dest,p)
        checks.append(matrix(p,dest,f))
    result=dict(pass_all=all(r['accepted']for r in checks),witness=sorted(witness),checks=checks,
                display='AgX 8bit 0.2126R + 0.7152G + 0.0722B',limit=dict(full=.1,region=.5,p95=2.),
                captures=report['captures'])
    save(qa/'repeat.json',result)
    for r in checks:
        if not r['accepted']:print('OUTLIER',r['a'],r['b'],r['display']['full']['mae'])
    print('REPEAT',len(checks),max(r['display']['full']['mae']for r in checks),
          max(v['mae'] for r in checks for v in r['display'].values()),max(v['p95']for r in checks for v in r['display'].values()))
    assert result['pass_all']

if __name__=='__main__':audit(OUT/sys.argv[1])
