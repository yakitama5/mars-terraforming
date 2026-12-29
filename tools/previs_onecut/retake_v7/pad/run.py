"""Blender本番。コマは上映Fで指定、保存は既存の物理コマ番号。"""
from pathlib import Path
import os
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock7 import BASE,OLD,OUT,OFFSET
sys.path.insert(0,str(BASE/'retake_v6'))
from shoot import launch04,SOURCES


def run(name,frames):
    assert os.environ['MARS_SERIAL_LOCK']==str(OLD/'cycles.lock')
    assert name.isidentifier()
    def physical(s):
        f=int(s)
        if not 96 <= f <= 347:
            raise ValueError(f)
        return str(f+OFFSET)
    spec=','.join('..'.join(physical(t) for t in segment.split('..')) for segment in frames.split(','))
    launch04.LOCAL=HERE
    launch04.work('camera7',BASE/'assets'/SOURCES[5],OUT/'pad'/name,['frames:'+spec])


if __name__=='__main__':
    run(*sys.argv[1:])
