"""書斎。実体のある指節、目の反射、切り分けた棚の光を統合。"""
from pathlib import Path
import runpy,sys
if __name__=='__main__':
    here=Path(__file__).resolve().parent
    take,spec,profile=sys.argv[1:]
    assert take.startswith('slate58') and profile=='final'
    invoke=runpy.run_path(str(here.parent/'drawing25/run.py'))['main']
    invoke.__globals__['HERE']=here
    invoke(take,spec,profile)
