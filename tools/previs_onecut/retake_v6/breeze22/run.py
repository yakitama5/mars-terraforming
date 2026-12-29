"""撮影用の起動手順を共有し、追加処理の入口だけを切り替える。"""
from pathlib import Path
import importlib.util
import sys

HERE=Path(__file__).resolve().parent
if __name__=='__main__':
    spec=importlib.util.spec_from_file_location('grass_take',HERE.parent/'scene02/run.py')
    parent=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    parent.__file__=str(HERE/'run.py')
    take,selection,mode=sys.argv[1:]
    assert take.startswith('breeze') and mode in ('final','preview')
    parent.run(take,selection,mode,'1234')
