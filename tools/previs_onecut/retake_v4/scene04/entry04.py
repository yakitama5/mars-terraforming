"""既存の基準撮影を保全し、入口の同時刻対照と補正区間だけを直列で追加する。"""
import sys
sys.dont_write_bytecode=True
from launch04 import *

if __name__=='__main__':
    with (CACHE/'render.lock').open('a')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        work('aperture04',PREVIOUS.parent/'motion01/land.blend',CACHE/sys.argv[1],sys.argv[2:])
