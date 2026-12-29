"""Scene 6の実行環境。承認素材は読み取り専用。"""
from pathlib import Path
import sys,os,math,json,hashlib
sys.dont_write_bytecode=True
SRC6=Path(__file__).resolve().parent
sys.path[:0]=[str(SRC6),str(SRC6.parent/'scene05')]
from base05 import BASE,VAULT,V3,LAND,read,dump,seal,sha
sys.path.insert(0,str(SRC6))
HOME=VAULT/'scene06'
LAST5=VAULT/'scene05/final01'
ASSET=BASE/'assets'
RAW=ASSET/'v2_gallery_models/_pipeline_runs/scene06/colab_bundle/scene06.blend'
OLD6=ASSET/'v2_gallery_models/_pipeline_runs/v3/scene06_720p30_mb_v3'
G0=2315
N=360
S=14.5
def mat(m):return [list(row)for row in m]
def version(path):return str(path.relative_to(BASE))
def signature(*files):return {version(p):sha(p)for p in sorted(set(files))}
def start():
    i=sys.argv.index('--')
    return Path(sys.argv[i+1]),sys.argv[i+2:-2]
def check():
    from bridge05 import verify_master
    h=verify_master()
    assert sha(LAST5/'handoff.json')=='b4584636214887f685bb20036a63557095ff83da0bf0095fab7d06dbd3dc9881'
    design=read(V3/'scene06/design_plan_v3.json')['reference']['sha256']
    for p,v in design.items():
        assert sha(ASSET/p)==v,p
    return h,design
if __name__=='__main__':
    import fcntl,launch04
    task,take,*args=sys.argv[1:]
    assert task.isidentifier()and take.isidentifier()and (SRC6/(task+'.py')).is_file()
    HOME.mkdir(exist_ok=True)
    with (HOME/'render.lock').open('a')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        launch04.LOCAL=SRC6
        launch04.work(task,LAND if task.startswith(('mist','blend','optical'))else RAW,HOME/take,args)
