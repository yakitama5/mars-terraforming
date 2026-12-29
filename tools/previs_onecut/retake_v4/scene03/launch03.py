"""動作・検証・撮影は同じロック内で1ジョブずつ行う。"""
import fcntl,sys,subprocess
from source03 import *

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
    with (VAULT/'render.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        act=sys.argv[1]
        if act=='extend':
            verify()
            for stage,src in [('build',STARTER),('rig',BANK/'people.blend'),('animal',BANK/'cast.blend')]:
                if (BANK/({'build':'people','rig':'cast','animal':'animal'}[stage]+'.blend')).exists():continue
                work('extension03',src,BANK,[stage])
        elif act in ('splice','test_splice'):
            work('splice03',STAGE,BANK,sys.argv[2:])
            if act=='test_splice':work('contacts03',BANK/'land.blend',BANK,[])
        else:work(act,BANK/'land.blend',CACHE/sys.argv[2],sys.argv[3:])
