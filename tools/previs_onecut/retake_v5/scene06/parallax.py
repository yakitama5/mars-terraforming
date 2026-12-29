"""飛行士の左に月着陸船を分離し、旗竿の左に地球を通すカメラの撮影と計測。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
import ground
ground.use()
import reframe,orbit,left_arc,numpy as np
reframe.install()
old=orbit.TRACK
new=left_arc.design(old)
for t in np.arange(-130,3011)/8:
    if t<=101 or t>=236:assert np.array_equal(old(t),new(t))
orbit.TRACK=new
import runpy
mode=sys.argv[sys.argv.index('--')+2]
runpy.run_path(str(folder/('measure.py' if mode in ('sight','geometry') else 'expose.py')),run_name='__main__')
