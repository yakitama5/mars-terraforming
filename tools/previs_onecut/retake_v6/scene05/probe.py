"""本番サイズのテストチャート。水、金属と体積が同時にある画素で収束を比較する。"""
from pathlib import Path
import sys
import json
import hashlib

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import launch

original=launch.effects05.controls
MODES={'frames':(24,8,.038),'dense':(32,8,.031),'test20':(20,6,.042)}

def control(shot,group,f):
    assert not shot.preview
    original(shot,'frames',f)
    cy=shot.sc.cycles
    limit,minimum,threshold=MODES[group]
    if f<135 or f>=739:limit,minimum,threshold=MODES['dense']
    cy.samples=limit
    cy.adaptive_min_samples=minimum
    cy.adaptive_threshold=threshold

def run(out,query):
    role={str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ROOT.glob('*.py'))}
    launch.seal(out/'profiles.json',dict(settings=MODES,code=role))
    launch.effects05.controls=control
    launch.run(out,query)

if __name__=='__main__':
    pos=sys.argv.index('--')
    run(Path(sys.argv[pos+1]),sys.argv[pos+2])
