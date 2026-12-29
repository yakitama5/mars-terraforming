"""月面の候補軌道をシルエットと位置で比較。Blenderでの再撮影は行わない。"""
import importlib
from explore import *


def show(name,model):
    path=importlib.import_module(name)
    orbit.TRACK=path.design(PREVIOUS)
    r=orbit.measure()
    cells=[]
    print(name,r['orbit_extent_deg'],r['minimum_speed_m_s'],flush=True)
    for t in [121,130,137,143,153,161,*range(164,179),182,186,190,198,202,206,209]:
        im,d=view(model,t,4)
        cells.append((f"F{t}    地球 {d['earth_read']:.0%}",im))
        print(t,*np.round(r['series'][t*8+130][4:],2),*d['earth'].mean(0).astype(int),d['lm'][:,0], d['lm_vs_hands'],int(d['earth_read']*100),flush=True)
    grid(BLOCKS/(name+'_full.png'),'候補   '+name,cells,5,332)


if __name__=='__main__':
    model=scene()
    for name in sys.argv[1:]:show(name,model)
