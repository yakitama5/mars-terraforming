"""本編に含めないS2 F0とタイトル中の回帰検査を同一条件で撮影する。"""
from pathlib import Path
import sys
from run import run
if __name__=='__main__':
    assert sys.argv[1].startswith('shared') and sys.argv[2]=='0'
    sys.argv[2]='0,34,35,36,37,38,55,56,57,58'
    run('scene02',sys.argv[1],Path(__file__).resolve().with_name('prologue.py'))
