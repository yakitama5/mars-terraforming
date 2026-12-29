"""別角度の検査のみ。撮影ロックとMetal実績を本編と共有する。"""
from pathlib import Path
import sys
from run import run
run('scene02',sys.argv[1],Path(__file__).resolve().with_name('macro.py'),'cast_clean')
