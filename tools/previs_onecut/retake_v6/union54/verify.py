"""非描画の全時点照合。テイク名と範囲を渡すと現像前の原画と撮影票も確認。"""
from pathlib import Path
import hashlib,json,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OUT=ROOT.parent/'assets/v6_retake_assets'
sys.path[:0]=[str(ROOT/'life31'),str(ROOT)]
from life31.run import frames


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


version=sha(HERE/'union.py')[:10]


def contacts():
    for chapter,seq in [('scene06',range(1,361)),('scene07',range(116))]:
        src=OUT/'union54'/chapter/version
        state=(src/'plss.json').read_bytes()
        if chapter=='scene06':
            first=state
        else:
            assert state==first
        assert read(src/'protected.json')['source']==sha(HERE/'union.py')
        rows=read(src/'contacts.json')
        assert [r['t'] for r in rows]==list(seq)
        for row in rows:
            assert row['shell_glass']==row['folds']==row['self']==0
            assert min(row[k] for k in ('joint','seat','hand','flag'))>0
            if 'before' in row:
                if chapter=='scene06' or row['t']==1:
                    assert row['before']==row['after']
                else:
                    assert row['after']['slots']['6']>0
        for key in ('joint','seat','hand','flag'):
            values=[r[key] for r in rows]
            print(chapter,key,min(values),max(values))


def signatures(folder,s):
    source=read(folder/'camera.json')['sources'] if s==6 else read(folder/'source.json')['source']
    for file in ('union54/union.py','union54/bed.py','gasket45/collar.py',
                 'settle46/relief.py','settle46/envelope.py','life31/pack.py'):
        assert source['retake_v6/'+file]==sha(ROOT/file)
def receipts(take,spec):
    sys.path.insert(0,str(ROOT/'master'))
    from negative import fresh
    for name,indices in frames(spec).items():
        s=int(name[-1])
        folder=OUT/f'scene0{s}'/take
        base=OUT/f'scene0{s}/masterV6_01'
        state=read(folder/'plss.json')
        assert state==read(OUT/f'union54/scene0{s}'/version/'plss.json')
        signatures(folder,s)
        if take.startswith("suit54"):
            floor=read(folder/'scree.json')
            expected=read(OUT/'settle46/scree_check.json')
            assert all(expected[k]==v for k,v in floor.items())
        for t in indices:
            path,info=fresh(folder,s,t,False)
            row=read(path.with_suffix('.json'))
            baseline=base/f'frames/{t:04}.json'
            if s==7 and not baseline.exists():
                old=read(OUT/f'scene07/previewV6_01/frames/{t:04}.json')
                for item in ('weight','fade','sun'):assert row['state'][item]==old['state'][item]
                for item in ('camera_world','focus_m','fstop','lens_mm','exposure_ev'):
                    assert row['state']['view']['camera'][item]==old['state']['view']['camera'][item]
            else:
                old=read(baseline)
                assert row['samples']==old['samples']
                if s==6:
                    assert row['camera']==old['camera'] and row['optics']==old['optics']
                    for item in ('dust','lights','press','sky','sun'):assert row['body'][item]==old['body'][item]
                    for k,geometry in old['body']['geometry'].items():
                        if k!='tripo_node_01a28cb2':assert row['body']['geometry'][k]==geometry
                else:
                    for item in ('weight','fade','sensor','sun','setting'):assert row['state'][item]==old['state'][item]
                    assert row['state']['view']['camera']==old['state']['view']['camera']
            print(row['G'],path,info['seconds'])


if __name__=='__main__':
    contacts()
    if len(sys.argv)>1:
        take,spec=sys.argv[1:]
        assert take.startswith('suit54') and take.isidentifier()
        receipts(take,spec)
        for name in ('scree','plss'):
            a,b=[OUT/key/take/(name+'.json') for key in ('scene06','scene07')]
            assert a.read_bytes()==b.read_bytes(),name
    print('VERIFIED',version)
