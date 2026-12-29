"""左母指・橈側と中指の荷重・眉を統合した書斎。"""
from pathlib import Path
import runpy,sys

if __name__=='__main__':
    here=Path(__file__).resolve().parent
    take,spec,profile=sys.argv[1:]
    assert take.startswith('still79')and profile=='final'
    shoot=runpy.run_path(str(here.parent/'drawing25/run.py'))['main']
    shoot.__globals__['HERE']=here
    shoot(take,spec,profile)
