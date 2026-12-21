"""試写と本番の全復号フレームを時系列で検査。PTS通りに読み、検査用の一覧も出す。"""
import subprocess
from pathlib import Path
import sys
from encode import command, OUT


def scan(name, fps):
    src = OUT/(name+'.mp4')
    path = OUT/name/'sequence'
    path.mkdir(exist_ok=True)
    subprocess.run(command('-re','-i',src,'-vf','scale=320:180,tile=5x6:padding=1',
                           '-fps_mode','passthrough','-q:v','2',path/'sheet_%03d.jpg'),check=True)


if __name__=='__main__':
    scan(sys.argv[1],int(sys.argv[2]))
