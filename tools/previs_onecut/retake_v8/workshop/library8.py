"""書斎の原画、記録、照合先。"""
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
ASSETS = BASE/'assets'
SIX = ASSETS/'v6_retake_assets/scene04'
SEVEN = ASSETS/'v7_retake_assets'
NEGATIVE = SEVEN/'prints/RunA/plates'
OUT = ASSETS/'v8_retake_assets/workshop'
FIRST, LAST = 1385, 1933
ENTRY, RAIL, EXIT = 58, 368, 394
TESTS = (67, 87, 125, 160, 219, 280, 305, 337)
PULL = 'Lens01'
RETURN = 'Book01'


def ref(f):
    if f <= 177:
        return SEVEN/'workshop/Cloth02'
    if f <= 469:
        return SIX/'still86B'
    if f <= 487:
        return SIX/'masterV6_01'
    return SEVEN/'cape/Jetty01/S4'


def load(path):
    return json.loads(path.read_text())


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name+'.writing')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    tmp.replace(path)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
