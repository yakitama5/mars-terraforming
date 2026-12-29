"""審査済みの原板と評価記録を読み取り専用で照合。"""
from pathlib import Path
import hashlib,json
LOCAL=Path(__file__).resolve().parent
PRIOR=LOCAL.parent/'scene02'
BASE=LOCAL.parents[1]
VAULT=BASE/'assets/v4_retake_assets'
PAST=VAULT/'scene02/final02'
CACHE=VAULT/'scene03'
BANK=CACHE/'motion01'
STAGE=PAST.parent/'motion01/stage.blend'
STARTER=BASE/'assets/v2_gallery_models/_pipeline_runs/scene02/colab_bundle/scene02.blend'
def read(path):return json.loads(path.read_text())
def dump(path,d):path.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,indent=1)+'\n')
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as file:
        for piece in iter(lambda:file.read(16777216),b''):h.update(piece)
    return h.hexdigest()

def verify():
    vote=read(PRIOR/'review.json')['finals'][-1]
    assert vote['verdict']=='PASS' and vote['take']=='final02'
    assert sha(PAST/'handoff.json')==vote['handoff_sha256']=='94d0fba3b33eefcd78701db39c0e849810beb8c5fea8c75326a65d4065fecbaa'
    hand=read(PAST/'handoff.json')
    needed={**hand['inputs'],**hand['trajectory']}
    for path,k in [(hand['mp4'],'mp4'),('decoded/0755.png','decoded_end'),('frames/0756.png','end_png'),('camera.json','camera'),('settings.json','settings'),('qa/capture.json','capture'),('qa/decoded.json','decode')]:
        needed[str((PAST/path).relative_to(BASE))]=hand[k+'_sha256']
    assert read(PAST/'qa/decoded.json')[-1]['rgb_sha256']==hand['decoded_end_rgb_sha256']
    assert vote['handles_sha256']==sha(PAST/'qa/handles.json')
    for name,d in needed.items():assert sha(BASE/name)==d,name
    BANK.mkdir(parents=True,exist_ok=True)
    dump(BANK/'verified.json',dict(handoff=vote['handoff_sha256'],inputs=needed,original=sha(STARTER)))
    return hand
