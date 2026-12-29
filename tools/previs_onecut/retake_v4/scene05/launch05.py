"""単一のMetal実行と出力先を固定し、各レンダーの両GPUをログで監視。"""
import sys,fcntl
sys.dont_write_bytecode=True
from base05 import *
import launch04
if __name__=='__main__':
    job,target,*args=sys.argv[1:]
    assert job in ('meter05','shoot05','layer05','macro05','plate05','inspect_fx05')
    assert target==Path(target).name and target not in ('','.','..')
    assert sha(LAND)==read(HERE/'input.json')['land']
    with (HERE/'render.lock').open('a')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        launch04.LOCAL=SRC
        launch04.work(job,LAND,HERE/target,args)
