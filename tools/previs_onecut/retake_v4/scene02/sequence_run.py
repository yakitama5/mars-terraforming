"""静止審査に通った試写の撮影を直列で開始する。"""
import re,sys
from pathlib import Path
from run import run
if __name__=='__main__':
    assert re.fullmatch(r'preview[0-9]{2}',sys.argv[1]) and sys.argv[2]=='all'
    run('scene02',sys.argv[1],Path(__file__).resolve().with_name('series.py'))
