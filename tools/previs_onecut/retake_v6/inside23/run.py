"""元の serial 排他・Metal 検査と同じ入口。Blender に渡す入口だけを隔離する。"""
from pathlib import Path
import sys, importlib.util

here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('original_run',here.parent/'scene02/run.py')
original=importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
original.__file__=__file__
if __name__=='__main__':
    take,frames,mode=sys.argv[1:]
    original.run(take,frames,mode,'1234')
