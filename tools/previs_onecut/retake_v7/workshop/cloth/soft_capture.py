"""独立したBlender内でCradle01の動作とCloth02の材質を組み合わせる。"""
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
    import soft_light
    soft_light.install(shot)
    print('VERIFIED Cloth02', soft_light.FaceResponse.weights, flush=True)


try:
    skin_bounce.install = decorate
    runpy.run_path(str(HERE.parent/'cradle/capture.py'), run_name='__main__')
finally:
    skin_bounce.install = prior
