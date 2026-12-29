"""灯具と物体の登録順を固定した直列撮影。"""
import sys
sys.dont_write_bytecode=True
from launch04 import *

if __name__=='__main__':
    with (CACHE/'render.lock').open('a')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        work('fixed04',PREVIOUS.parent/'motion01/land.blend',CACHE/sys.argv[1],sys.argv[2:])
