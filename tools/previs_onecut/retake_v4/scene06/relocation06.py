"""カメラを移す側と受ける側を別のBlenderで独立に組み立てる。"""
from base06 import *
import launch04,fcntl
def execute(take,sequence):
    launch04.LOCAL=SRC6
    with (HOME/'render.lock').open('a')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for mode in sequence:
            assert mode in ('source','shift','readback')
            directory=take/{'source':'original','shift':'relocated','readback':'reader'}[mode]
            launch04.work('relocate06'if mode!='readback'else 'readback06',RAW,directory,[take.name,mode])
if __name__=='__main__':execute(HOME/sys.argv[1],sys.argv[2:])
