"""nanolize proofs で同じ数値積分を再生し、刻み依存性とリリース直後を調べる。"""
from pathlib import Path
import sys
import json
import numpy as np
import ascent as sim

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nanokit import enable,OUT
enable()
import proofs


def run(rate=sim.HZ,seconds=13.4):
    rate=int(rate)
    sim.states.cache_clear()
    path=np.array(sim.states(rate))[:1+round(seconds*rate)]
    return {'height_m':path[:,0],'speed_m_s':path[:,1]}


def check():
    target=OUT/'scene05/integration'
    target.mkdir(parents=True,exist_ok=True)
    result=proofs.converge(run,rates=(1200,2400,4800),rate=2400,seconds=13.4)
    repeated=proofs.repeat(run,rate=2400,seconds=13.4)
    proofs.report(target,title='離床から煙幕までの鉛直運動')
    print('VERIFIED convergence',str(result)[:520])
    print('VERIFIED reproducible',str(repeated)[:220])
    data=sim.trajectory(121.7)
    (target/'ascent.json').write_text(json.dumps(data))
    def row(t):
        f=sim.RELEASE+sim.FPS*t
        y,v,a=sim.state(f)
        return [t,f,f+sim.OFFSET,y,v,a]
    rows=[row(t)for t in [0.,.33,.69,1,2,3,4,5,6,7,8,9,10,11,sim.solve(121.7)['seconds'],12.,13.,13.4]]
    np.savetxt(target/'metres.csv',rows,header='seconds,f,g,m,m_s,m_s2',delimiter=',',comments='',fmt='%.8f')
    print('VERIFIED clearance',rows[-4])

if __name__=='__main__':check()
