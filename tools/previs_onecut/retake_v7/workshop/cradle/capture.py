"""独立したBlenderプロセス内で、室内の組み立てにCradle01の姿勢だけを渡す。"""
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import pose

previous = sys.modules['chin_support']
try:
    sys.modules['chin_support'] = pose
    runpy.run_path(str(HERE.parent/'capture.py'), run_name='__main__')
finally:
    sys.modules['chin_support'] = previous
