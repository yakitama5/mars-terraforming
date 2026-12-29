"""前作末尾と検査専用のF0、実際の冒頭F1を原画で検査。"""
from verify_preview import *


if __name__=='__main__':
    folder=OUT/sys.argv[1]
    shared=OUT/sys.argv[2]
    verify_match(folder,shared)
    boundary(folder,shared)
