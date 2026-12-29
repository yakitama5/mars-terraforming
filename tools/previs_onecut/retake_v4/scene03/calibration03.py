"""試写の前作との差を、中心・実補間・標本に分ける。照合画像を本編に混ぜない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import still03
from still03 import *

class Tests(Take):
    def put(self,n,variant):
        sc=self.sc
        row=super().put(n,variant)
        if n==0:
            prev=PAST.parent/'preview02'
            prior=read(prev/'qa/capture.json')['frames'][-1]
            assert all(row['lamps'][k]==v for k,v in prior['lighting'].items())
            if variant=='linear':
                # 前作試写は端の2区間が線形。試験終了直前にだけ補正前へ戻す。
                report=read(PAST/'qa/handles.json')
                assert values(sc.camera,OFFSET)==report['output']
                for k,fc in c1.controls(sc.camera).items():
                    if k not in report['pre']['channels']:continue
                    for p,v in zip(c1.local(fc,OFFSET,.125),report['pre']['channels'][k]['keys']):
                        assert list(p.co)==v['co']
                        p.interpolation=v['interpolation']
                    fc.update()
                clock(sc,n)
                assert values(sc.camera,OFFSET)==report['input']
            cy=sc.cycles
            cy.samples=prior['samples']
            cy.adaptive_min_samples=prior['min_samples']
            cy.adaptive_threshold=prior['threshold']
            row.update(samples=cy.samples,min_samples=cy.adaptive_min_samples,threshold=cy.adaptive_threshold,
                       exposures=values(sc.camera,OFFSET))
        row['calibration']=sha(Path(__file__))
        return row

if __name__=='__main__':
    still03.Take=Tests
    cases='clear_moon:65,85,98,124,156,300;clear_sky:65,85,98,124,156,300;no_orb:124,156,196,240,300;no_ground:98,99,118;ground:119;no_sea:162,195,196;matched:0;linear:0'
    still03.capture(bpy.context.scene,Path(sys.argv[sys.argv.index('--')+1]),cases)
