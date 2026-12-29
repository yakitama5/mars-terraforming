"""振り抜きと材質を加えた撮影用。run.py の e 版とは別に起動する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
from run import original

original.__file__=str(Path(__file__).resolve().parent/'finish/polish.py')
if __name__=='__main__':
    take,frames,mode=sys.argv[1:]
    original.run(take,frames,mode,'1234')
