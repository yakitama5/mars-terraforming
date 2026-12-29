from pathlib import Path
import sys,os,math,json,hashlib
sys.dont_write_bytecode=True
SRC=Path(__file__).resolve().parent
sys.path[:0]=[str(SRC.parent/'scene04'),str(SRC)]
from basis04 import BASE,LOCAL,VAULT,read,dump,sha
HERE=VAULT/'scene05'
LAST=VAULT/'scene04/final01'
OLD=BASE/'assets/v2_gallery_models/_pipeline_runs/v3/scene05_720p30_mb_v3'
LAND=VAULT/'scene03/motion01/land.blend'
V3=BASE/'v3'
G5=2052
END=263
def seal(path,obj):
    if path.exists():assert read(path)==json.loads(json.dumps(obj,default=lambda v:v.item())),path
    else:dump(path,obj)
    return sha(path)

def dump(path,obj):
    # 5.3のmathutilsのビューにはnp.float32が混在するため、型を数値のまま保持。
    path.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,default=lambda v:v.item()))
