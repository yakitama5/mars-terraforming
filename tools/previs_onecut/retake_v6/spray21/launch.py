"""第5章の散水を本番と同一のロック・照明・原板で追加露光。"""
import os
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from shoot import OUT,BASE,SOURCES,launch04


if __name__=='__main__':
    assert os.environ['MARS_SERIAL_LOCK']==str(OUT/'cycles.lock')
    title,timing=sys.argv[1:]
    assert title.startswith('stockSpray') and title.isidentifier()
    assert timing.startswith('frames:')
    launch04.LOCAL=HERE
    launch04.work('measured',BASE/'assets'/SOURCES[5],OUT/'scene05'/title,[timing])
