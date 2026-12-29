"""I07i 撮影前に各原板の連続性と入力署名を確認。標準ライブラリのみ。"""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'assets/v6_retake_assets/scene04'
SRC=('candidate.py','fingertip.py','rehearsal.py','guide04.py','guide_blade.py','repose08.py','release09.py','turnback09.py',
    'motion12Act.py','motion12Film.py','motion12Pose.py','motion11Pose.py','motion10Pose.py','motion10Pressure.py','motion10Ink.py')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest():
    folder=BASE/'motion12'
    files=[folder/'report.json',folder/"face.npz",BASE/'turnbackF.npz',BASE/'motion11/report.json',*sorted(folder.glob('0*.npz'))]
    return {str(p.relative_to(BASE)):digest(p)for p in files}
def await_input():
    folder=BASE/'motion12'
    rows=json.loads((folder/'report.json').read_text())
    assert len(rows)==1968 and not any(r['issues']or any(r['inside'].values())for r in rows)
    assert not any(n for r in rows if 247<=r['f']<=325 for n,d in r['free09'].values())
    assert not any(n for r in rows for n,d in r.get('left11',{}).values())
    distances=[r['guide_mm']for r in rows if 269<=r['f']<=307.5]
    assert len(distances)==393 and min(distances)>.015 and max(distances)<.14
    for k in SRC:assert digest(HERE/k)==digest(folder/k),k
    assert manifest()==json.loads((folder/'input.json').read_text())
    print('VERIFIED motion12',len(rows),len(distances),min(distances),max(distances),flush=True)
if __name__=='__main__':await_input()
