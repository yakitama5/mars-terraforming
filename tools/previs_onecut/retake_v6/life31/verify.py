"""CPU の引き継ぎ証跡と本番撮影後の各原板の署名・時計を検査。"""
import hashlib
import json
from pathlib import Path
import sys
from run import frames

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'assets/v6_retake_assets'
PACK=hashlib.sha256((HERE/'pack.py').read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def test():
    assert frames('S6:1,3..5;S7:1,114-115')=={'S6':[1,3,4,5],'S7':[1,114,115]}
    for invalid in ('','S6:0','S6:361','S7:116','S7:1,1','S6:4-1','S6:1;S6:2','S5:1','S7:1;dark:2'):
        try:frames(invalid)
        except ValueError:continue
        raise AssertionError(invalid)
    seq=frames('S6:1..360;S7:1..115')
    assert [2680+f for f in seq['S6']]+[3040+f for f in seq['S7']]==list(range(2681,3156))
    root=OUT/'life31'
    for s,expected in [(6,range(1,361)),(7,range(116))]:
        folder=root/f'scene0{s}'/PACK[:10]
        state=read(folder/'plss.json')
        if s==6:reference=state
        else:assert reference==state
        assert state['source']==PACK and state['unchanged']==39377
        rows=read(folder/'contacts.json')
        assert [r['t']for r in rows]==list(expected)
        assert not any(r['hits'] or r['folds'] or r['self']for r in rows)
        assert all(r['joint']>0 and r['earliest']>=6536 for r in rows)
        motion=read(folder/'motion.json')
        assert [r['t']for r in motion]==list(expected)
        assert all(r['same'] and not r['glove_intersections'] and r['flag']>.17 for r in motion)
        print(s,len(rows),'旗と手袋までの最小距離 m',*[min(r[k]for r in motion)for k in ('flag','hand')])


def receipts(take,spec):
    sys.path.insert(0,str(HERE.parent/'master'))
    from negative import fresh
    for name,indices in frames(spec).items():
        s=int(name[-1])
        folder=OUT/f'scene0{s}'/take
        base=OUT/f'scene0{s}/masterV6_01'
        state=read(folder/'plss.json')
        assert state==read(OUT/f'life31/scene0{s}'/PACK[:10]/'plss.json')
        if take.startswith('foot31'):
            floor=read(folder/'scree.json')
            expected=read(OUT/'life31/scree_check.json')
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
    test()
    if len(sys.argv)>1:receipts(*sys.argv[1:])
