"""灯具と接写も本編と同じ色で撮る。"""
from pathlib import Path
import sys,runpy

if __name__=='__main__':
    here=Path(__file__).resolve().parent
    take,spec,profile=sys.argv[1:]
    assert take.startswith('still86') and take.isidentifier() and profile=='final'
    shoot=runpy.run_path(str(here.parent/'drawing25/run.py'))['main']
    shoot.__globals__['HERE']=here
    shoot(take,spec,profile)
