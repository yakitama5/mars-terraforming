"""drawing25 のメイン起動経路を維持し、Blender の入口だけを分離する。"""
from pathlib import Path
import sys,runpy
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
if __name__=='__main__':
    take,selection,quality=sys.argv[1:]
    assert take.startswith(('bench29','previewBench29'))
    original=runpy.run_path(str(here.parent/'drawing25/run.py'))['main']
    original.__globals__['HERE']=here
    original(take,selection,quality)
