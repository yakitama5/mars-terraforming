"""試写の順方向撮影・対照・別起動を直列化。"""
from join06 import *
from shots06 import TEST
REPEAT=[360,345,276,212,181,143,136,103,98,94,82,29,14,0]
CONTROLS=dict(nodust=TEST,ordinary=[0,14,28,82,98,136,212,324,345,360],bare=[14,82,98,136,212,345,360],
              lunar=[0,14,28,29],raw=[0,14,20,21,28,29])
def plan(take):
    assert take.name.startswith('preview')
    folder=HOME/'proxy01'
    inputcheck(folder)
    assert read(take/'approval.json')['still']['validation_sha256']==sha(STILL/'qa/validation.json')
    def work(script,dest,*args):
        subprocess.run([sys.executable,'-B',SRC6/'base06.py',script,dest,*args],check=True)
    work('mist_trace06','optics480','proxy')
    work('planet06','sky480','proxy')
    work('shoot06',take.name,'proxy','frames:0..360')
    spec=lambda groups:';'.join(k+':'+','.join(str(t)for t in frames)for k,frames in groups.items())
    work('shoot06',take.name,'proxy',spec(CONTROLS))
    work('shoot06',take.name,'proxy',spec(dict(reverse=REPEAT,frames=[0,14,82,94,136,212,360])))
if __name__=='__main__':plan(HOME/sys.argv[1])
