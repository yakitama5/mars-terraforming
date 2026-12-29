"""書斎の本撮影も接写も同じリグを組み立てる。"""
import sys
from pathlib import Path
import runpy

if __name__=='__main__':
    here=Path(__file__).resolve().parent
    take,spec,profile=sys.argv[1:]
    assert take.startswith('still83') and take.isidentifier() and profile=='final'
    shoot=runpy.run_path(str(here.parent/'drawing25/run.py'))['main']
    shoot.__globals__['HERE']=here
    shoot(take,spec,profile)
