"""書斎。鉛筆の軌道と新しい身振り・照明を保持した本番撮影。"""
import sys,runpy
from pathlib import Path
if __name__=='__main__':
    here=Path(__file__).resolve().parent
    take,spec,quality=sys.argv[1:]
    assert take.startswith('opal43') and quality=='final'
    invoke=runpy.run_path(str(here.parent/'drawing25/run.py'))['main']
    invoke.__globals__['HERE']=here
    invoke(take,spec,quality)
