"""Cradle01 を同じ順序で組み、手の補正処理後だけ服と顔の反射を追加する。"""
import sys
import runpy
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import skin_bounce

prior = skin_bounce.install


def decorate(shot):
    prior(shot)
    import textile
    textile.install(shot)
    print('VERIFIED Cloth01 材質の設定完了', flush=True)


try:
    skin_bounce.install = decorate
    runpy.run_path(str(HERE.parent/'cradle/capture.py'), run_name='__main__')
finally:
    skin_bounce.install = prior
