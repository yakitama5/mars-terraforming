"""動作・検証・撮影は同じロック内で1ジョブずつ行う。"""
import fcntl,sys,subprocess
from basis04 import *

def work(job,blend,folder,args):
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/(job+'.log')).open('a') as log:
        cmd=['/Applications/Blender.app/Contents/MacOS/Blender','--factory-startup','--disable-autoexec','-b',blend,
             '--debug-cycles','--python-exit-code','1','-P',LOCAL/(job+'.py'),'--',folder,*args,'--cycles-device','METAL']
        print('START',job,folder.name,flush=True)
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as p:
            flags=set()
            for line in p.stdout:
                log.write(line)
                if line.startswith(('STEP ','PROGRESS ','SHOT ','BEGIN_FRAME','VERIFIED ','METAL ','TEST ','FATAL ')):
                    print(line.strip()[:280],flush=True)
                    log.flush()
                if 'ERROR Failed to load' in line or ('WARNING Image file' in line and 'does not exist' in line):
                    log.flush()
                    p.terminate()
                    raise RuntimeError(line)
                for label in ('Path tracing on:', 'Denoising on:'):
                    if label in line:
                        if '(Metal)' not in line or 'Apple M5 Pro' not in line:
                            p.terminate()
                            raise RuntimeError(line)
                        flags.add(label)
                if 'Type: OpenImageDenoise' in line:flags.add('oidn')
                if line.startswith('SHOT '):
                    if len(flags)!=3:
                        p.terminate()
                        raise RuntimeError(flags)
                    flags.clear()
            if p.wait():raise RuntimeError(log.name)

if __name__=='__main__':
    with (CACHE/'render.lock').open('a')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        act=sys.argv[1]
        if act=='stage':
            work('stage04',ORIG,CACHE/'stage01',[])
        elif act=='survey':
            work('survey04',PREVIOUS.parent/'motion01/land.blend',CACHE/'survey01',[])
        elif act in ('stage_test04','still04','exit04'):
            work(act,PREVIOUS.parent/'motion01/land.blend',CACHE/sys.argv[2],sys.argv[3:])
        else:raise ValueError(act)
