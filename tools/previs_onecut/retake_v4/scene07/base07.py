"""最終景の原板読出し、署名、直列撮影。"""
from pathlib import Path
import sys,os,math,hashlib,json
sys.dont_write_bytecode=True
SRC7=Path(__file__).resolve().parent
sys.path.insert(0,str(SRC7.parent/'scene06'))
from base06 import BASE,VAULT,RAW,V3,HOME,SRC6,read,dump,sha,seal,mat,version,signature,start,S
if __name__!="__main__":import bridge06
sys.path[:0]=[str(SRC7),str(SRC6)]
CACHE=VAULT/'scene07'
PRIOR=HOME/'final01'
MOVIE=BASE/'assets/v2_gallery_models/_pipeline_runs/v3/scene07_720p30_mb_v3'
ORBITAL=BASE/'assets/v2_gallery_models/_pipeline_runs/scene07/colab_bundle/scene07.blend'
F0=2675
END=560
def verify():
    h=bridge06.verify_master()
    assert sha(PRIOR/'handoff.json')=='97fb92bfc599bfbea383fc761f48127c474a42d99d8d6292b3605d4feea498ab'
    d=read(V3/'scene07/design_plan_v3.json')['reference']['sha256_relative_to_previs_onecut']
    for k,v in d.items():assert sha(BASE/k)==v,k
    assert sha(MOVIE.with_suffix('.mp4'))=='a7f3a9c4da78fb21348f1784dce92f8728acd2f8fd70bad1b25c12b741aa9e6c'
    return h,d
def code():
    return signature(*[Path(m.__file__).resolve()for m in sys.modules.copy().values()if getattr(m,'__file__',None)and str(m.__file__).endswith('.py')and Path(m.__file__).resolve().is_relative_to(BASE)],SRC7/'base07.py',SRC7.parent/'scene04/launch04.py')
if __name__=='__main__':
    import launch04,fcntl
    job,take,*args=sys.argv[1:]
    assert job.isidentifier()and take.isidentifier()
    CACHE.mkdir(exist_ok=True)
    launch04.LOCAL=SRC7
    with (CACHE/'render.lock').open('a')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        launch04.work(job,ORBITAL if job=='cargo07'else RAW,CACHE/take,args)

