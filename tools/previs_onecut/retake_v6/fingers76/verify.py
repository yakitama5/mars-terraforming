"""検査結果と撮影原画の監査。引数は任意の撮影 JSON。"""
from pathlib import Path
from hashlib import sha256
import json
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from knuckle40.audit import verify

report=json.loads((HERE.parents[1]/'assets/v6_retake_assets/fingers76/test.json').read_text())
assert sha256((HERE/'grip.py').read_bytes()).hexdigest()==report['code']
rows={row['knuckle40']['frame']:row for row in report['rows']}
for f,row in rows.items():
    verify(row['knuckle40'])
    p=row['pressure']
    assert not p['flips'] and not any(p['hits'].values())
    assert {'pen','rule','sleeve'}<=p['hits'].keys()
    if f<=239 or f>=331:
        assert not p['max_mm']
    assert p['Index']['before']['low']==p['Index']['after']['low']
    if row['pose']:
        assert row['pose']['restored']==row['pose']['revised']
    if f in (290,307,315):
        assert p['Index']['after']['rule_mm']<.15 and p['Mid']['after']['rule_mm']>10.
    if p['project']:
        assert all(d['count']>0 for d in p['project'].values())
        if f in (290,307):
            assert p["project"]["Mid nail"]["pixels"]>6. and p["project"]["Index nail"]["pixels"]==0.
            print(f,p['project'])
for arg in sys.argv[1:]:
    frame=json.loads(Path(arg).read_text())
    verify(frame['knuckle40'])
    f=frame['frame']
    if 239<=f<=331 and f in rows:
        assert frame['knuckle40']['sha256']['body']==rows[f]['knuckle40']['sha256']['body'],f
print('VERIFIED',len(rows),'original',sum(bool(r['original']) for r in rows.values()),
      'pose',sum(bool(r['pose']) for r in rows.values()),'frames',len(sys.argv)-1)
