"""透過する飛沫の比較撮影用。"""
import os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from shoot import OUT,BASE,SOURCES,launch04

if __name__=='__main__':
    assert os.environ['MARS_SERIAL_LOCK']==str(OUT/'cycles.lock')
    title,frames,profile=sys.argv[1:]
    assert title.startswith('stockSpray') and title.isidentifier() and profile=='final'
    launch04.LOCAL=HERE
    launch04.work('measured',BASE/'assets'/SOURCES[5],OUT/'scene05'/title,['frames:'+frames])
