"""本番02で触るカメラ終端だけを原板に適用し、対照2枚と本番1枚を撮影。"""
from pathlib import Path
import sys
from run import run

if __name__=='__main__':
    assert sys.argv[1:] in (['final02','check'],['final02','shoot'])
    run('scene02',sys.argv[1],Path(__file__).resolve().with_name('patch_frame.py'))
