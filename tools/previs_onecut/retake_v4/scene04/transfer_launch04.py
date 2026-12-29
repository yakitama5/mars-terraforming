"""後続の実制作を行わず、S4の共有時刻・露光だけを別起動で照合する。"""
import sys
sys.dont_write_bytecode=True
from launch04 import *
if __name__=='__main__':
    with (CACHE/'render.lock').open('a')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        work('transfer04',PREVIOUS.parent/'motion01/land.blend',CACHE/'final01'/sys.argv[1],[])
