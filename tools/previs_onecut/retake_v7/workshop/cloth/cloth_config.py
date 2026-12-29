"""Cradle01 の形状を引き継ぐ、独立した材質試写の保存先。"""
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2]
ASSETS = BASE/'assets'
ORIGINAL = ASSETS/'v7_retake_assets/workshop/Cradle01'
STORE = ORIGINAL.parent/'Cloth01'
SHOTS = (67, 87, 125, 149, 160)
FRAMES = tuple(range(45, 178))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def write(path, data):
    tmp = path.with_name(path.name+'.writing')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    tmp.replace(path)
