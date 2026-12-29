from pathlib import Path
import sys,os,math,json,hashlib
sys.dont_write_bytecode=True
LOCAL=Path(__file__).resolve().parent
BASE=LOCAL.parents[1]
VAULT=BASE/'assets/v4_retake_assets'
CACHE=VAULT/'scene04'
HAND=CACHE/'hand02'
ORIG=BASE/'assets/v2_gallery_models/_pipeline_runs/scene04/colab_bundle/scene04.blend'
PREVIOUS=VAULT/'scene03/final01'
sys.path[:0]=list(map(str,[LOCAL,LOCAL.parent,LOCAL.parent/'scene03',BASE/'v3',BASE]))
def read(path):return json.loads(path.read_text())
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False))
def sha(path):
    with path.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
