"""固定、足元、終端を共有する通信部の別テイク。データはテイクごとに保存。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
import ground
ground.use()
import reframe
reframe.install()
import runpy
mode=sys.argv[sys.argv.index('--')+2]
runpy.run_path(str(folder/('measure.py' if mode in ('sight','geometry') else 'expose.py')),run_name='__main__')
