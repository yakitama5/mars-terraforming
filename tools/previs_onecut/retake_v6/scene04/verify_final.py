"""最終のCPU組み立て、筆記の姿勢、露光の確認。"""
from sections import ROOT,np,json
import sys,hashlib
from pathlib import Path
def check(take,fit):
    dest=ROOT/take
    folder=ROOT/fit
    report=json.loads((dest/'report.json').read_text())
    assert len(report)==1610 and not any(record['issues']for record in report)
    assert not any(v for r in report for v in r['inside'].values())
    rel=json.loads((dest/'easing.json').read_text())[take]
    assert rel['R_Ring']['PIP']['first_025']<rel['R_Pinky']['PIP']['first_025']<318.
    picks=json.loads((dest/'digits.json').read_text())
    assert all(row['cuff_self']>=0 and all(v>=0 for k,v in row.items()if '/'in k)for row in picks.values())
    matches=json.loads((folder/'assembly.json').read_text())
    ref=[row for row in matches if row['error_mm'] is not None]
    assert {120,230,270,290,307,312,315,325,350}.issubset(row['f']for row in ref)
    limits={k:max(row['error_mm'][k]for row in ref)for k in ('xyz','band','rule','pen')}
    assert all(limits[k]<=.001 for k in ('band','rule','pen')) and limits['xyz']<=.010
    assert matches[-1]['f']==549 and matches[-1]['mark']['opacity']==0.
    for item,digest in json.loads((folder/'nail_probe.json').read_text()).items():
        source=(ROOT if item.endswith('npz')else Path(__file__).resolve().parent)/item
        assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
    contact=json.loads((dest/'contacts.json').read_text())[take]
    assert contact['draw']['ruler_travel_mm'][-1]<.001
    print('Maximum error',limits)
    print('Contact',contact['draw'])
    print('Cuff',contact['cuff']['gap_mm'])
    print('Assembly',len(ref),'of',len(matches))
    summary=dict(assembly_frames=[r['f']for r in ref],max_error_mm=limits,
                 samples=len(report),issues=0,inside=0,contact=contact['draw'])
    (dest/'verification.json').write_text(json.dumps(summary,indent=2))

if __name__=='__main__':check(*sys.argv[1:])
