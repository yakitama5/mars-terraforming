"""本番撮影。引数の最終枚まで生成し、次回はSHA確認済みの連続枚を飛ばす。"""
import sys
from pathlib import Path
from run import run

if __name__=='__main__':
    assert sys.argv[1]=='final01' and 1<=int(sys.argv[2])<=756
    run('scene02','final01',Path(__file__).resolve().with_name('final_frames.py'))
