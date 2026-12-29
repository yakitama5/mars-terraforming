"""左足跡と装具の固定部を同時に撮影。第6章の末尾と第7章の始点で同じ形状を使う。"""
from pathlib import Path
import os,sys,re
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT/'life31'),str(ROOT)]
from life31.run import frames
from shoot import OUT,BASE,SOURCES,launch04
if __name__=='__main__':
    assert os.environ['MARS_SERIAL_LOCK']==str(OUT/'cycles.lock')
    title,spec,quality=sys.argv[1:]
    assert re.fullmatch('suit46[A-Z][0-9]*',title) and quality=='final'
    launch04.LOCAL=HERE
    for name,seq in frames(spec).items():
        s=int(name[1])
        launch04.work('bed',BASE/'assets'/SOURCES[s],OUT/f'scene0{s}'/title,['native','frames:'+','.join(map(str,seq))])
