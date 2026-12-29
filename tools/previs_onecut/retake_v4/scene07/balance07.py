from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))

"""入口の14標本再現、各標本切替前後だけ同じ時刻で標本を逆に入れる。"""
import shoot07_local as camera
from base07 import start
original=camera.profile
def control(shot,f,variant):
    values=original(shot,f,variant)
    cy=shot.sc.cycles
    if f in (0,1):spec=(14,6,.046)
    elif f in (16,160):spec=(20,8,.042)
    elif f in (17,159):spec=(16,6,.044)
    else:raise AssertionError(f)
    cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold=spec
    return dict(values,samples=cy.samples,minimum=cy.adaptive_min_samples,threshold=cy.adaptive_threshold)
if __name__=='__main__':
    folder,args=start()
    camera.profile=control
    camera.run(folder,'proxy','pick:0,1,16,17,159,160')
