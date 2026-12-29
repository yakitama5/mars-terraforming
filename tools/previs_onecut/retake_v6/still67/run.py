"""検証済の時計を保って手指の演技と計測用レンズを追加する。"""
from pathlib import Path
import runpy,sys
if __name__=='__main__':
    here=Path(__file__).resolve().parent
    take,spec,profile=sys.argv[1:]
    assert take.startswith('still67')and profile=='final'
    shoot=runpy.run_path(str(here.parent/'drawing25/run.py'))['main']
    shoot.__globals__['HERE']=here
    shoot(take,spec,profile)
