"""発射台の新規実写寸法ショット。撮影指定は上映時計 F。露光ファイル名は打上げ物理時計。"""
import os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'scene05')]
from shoot import OUT,BASE,SOURCES,launch04
from ignition26.countdown import physical
if __name__=='__main__':
    assert os.environ['MARS_SERIAL_LOCK']==str(OUT/'cycles.lock')
    title,timing,quality=sys.argv[1:]
    assert title.startswith('launch26') and title.isidentifier() and quality=='final'
    def source(k):
        n=int(k)
        assert 51<=n<=572
        return str(physical(n))
    exposures=[ '..'.join(map(source,segment.split('..'))) for segment in timing.split(',')]
    launch04.LOCAL=HERE
    launch04.work('measured',BASE/'assets'/SOURCES[5],OUT/'scene05'/title,['frames:'+','.join(exposures)])
