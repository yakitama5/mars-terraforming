"""同一の照明、着地判定、代表カメラから左右の斜面を比較。"""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'life31'),str(here.parent)]
import test_scree as test
from settle46 import relief
import numpy as np
from scree import C,BASIS

if __name__=='__main__':
    dest=relief.DEST
    dest.mkdir(exist_ok=True)
    test.DST=dest
    relief.apply()
    test.test()
    f=test.topo.Floor()
    def survey():
        u=np.arange(-200,201)
        p=C+BASIS[0]*(u[:,None]/1000.)
        return 1000*(f.sample(*p[:,:2].T)-p[:,2])
    old=survey()
    test.prepare(f)
    now=survey()
    np.savetxt(dest/'section.csv',np.stack((np.arange(-200,201),old,now),1),delimiter=',',fmt='%.4f',header='u_mm,before_mm,after_mm')
    print('断面',np.round(now[::20],1))
    assert abs(now[280]-now[260])<15 and abs(now[120]-now[140])<15
