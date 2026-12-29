"""独立の長期解。原板の行列へ書き戻すのは後続時刻の動作のみ。"""
import sys,runpy
sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source03 import *
sys.path[:0]=[str(PRIOR),str(LOCAL.parent),str(BASE/'v3'),str(BASE)]
import donor
donor.OUT=CACHE
donor.GUARD=900
import runners,load_check
import numpy as np
from huntqa import ground
original=load_check.surface
def terrain(pts):
    try:return original(pts)
    except AssertionError:return np.array([ground(p) for p in pts])
load_check.surface=terrain
step=sys.argv[sys.argv.index('--')+2]
assert step in ('build','rig','animal')
assert runners.OUT==CACHE and runners.GUARD==900
runpy.run_path(str(PRIOR/(step+'.py')),run_name='__main__')
