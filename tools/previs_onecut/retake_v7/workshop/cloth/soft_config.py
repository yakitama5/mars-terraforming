"""衣装を残して顔の反射だけを調整する独立テイク。"""
from cloth_config import STORE as FIRST
from cloth_config import HERE, BASE, ASSETS, ORIGINAL, SHOTS, FRAMES, sha, read, write

STORE = FIRST.parent/'Cloth02'
PROOF = ORIGINAL/'proof3'
OCEAN = STORE.parents[1]/'ocean'
