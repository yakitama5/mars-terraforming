"""弾道検査時の粒と露光に渡した位置、速度、半径と時刻を全粒で照合する。"""
import sys
from pathlib import Path
import json,hashlib

SRC=Path(__file__).resolve().parent
OUT=SRC.parents[1]/'assets/v6_retake_assets/scene05'
def read(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def prove(name,sim):
    directory=OUT/name
    truth=OUT/sim/'audit.json'
    data=read(truth)
    negative=read(directory/'negative.json')
    code=negative['programs']
    life_name=OUT/('life'+sim[4:])/'history.json'
    life=read(life_name) if 'contacts' in negative else None
    if life:
        assert life['implemented']
        contacts=OUT/('steel01' if 'steel_mask.py' in code else 'deluge01')/'contacts.npz'
        assert negative['contacts']==life['table']==digest(contacts)
        assert digest(directory/'release.npz')==read(OUT/'deluge02/checks.json')['geometry']
        assert digest(SRC/'skirts.py')==code['skirts.py']
    for filename,h in data['sha'].items():
        p=SRC/filename if filename!='spray.py' else SRC.parents[1]/'v3'/filename
        # 旧試写はその撮影で固定したプログラムで照合。本番は実行計画に署名した現行ファイル。
        if directory.joinpath('source',filename).is_file():p=directory/'source'/filename
        assert digest(p)==h
        if filename in code:assert code[filename]==h
    stats={}
    inputs={}
    for p in sorted((directory/'frames').glob('*.json')):
        a=read(p)
        f=a['frame']
        b=a['vfx']
        assert a['sha256']==digest(p.with_suffix('.png'))
        inputs[f]=digest(p)
        if not 65<=f<=527:
            assert not b['spray'] and not any(b['particles']),(f,b['particles'])
            continue
        expected=data['frames'][str(f)]
        if life:
            record=life['frames'][str(f)]
            assert record.get('rebound',{})==b['deck_proof'],(f,'rebound')
            for key in ('primary','secondary'):
                assert record[key]==b['spray'][key],(f,key)
        for i,k in [(0,'primary'),(2,'secondary')]:
            q=expected[k]
            assert not q['opposite'] and q['velocity_error']<1.e-5
            assert b['particles'][i]==q['count']==b['spray'][k]['count']
            assert b['spray'][k]['sha256']==q['sha256'],(f,k)
        stats[f]=b['particles']
    assert len(stats)>0
    result=dict(test=digest(truth),sources=inputs,matched=stats)
    if life:
        result.update(contacts=life['table'],history=digest(life_name))
    target=directory/'qa'
    target.mkdir(exist_ok=True)
    (target/'spray.json').write_text(json.dumps(result,indent=1)+'\n')
    print('VERIFIED',len(stats),'exposures',sum(a[0]+a[2] for a in stats.values()),'particles')

if __name__=='__main__':prove(*sys.argv[1:])
