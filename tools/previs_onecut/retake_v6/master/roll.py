"""監督審査後に確定した区間を章別に撮影する。一度に一つのBlenderだけを起動。"""
from pathlib import Path
import os
import json
import sys
import subprocess
import time
from gates import SRC,BASE,OUT,book,approvals,digest

TAKES=SRC/'master/shots.json'
TOOLS={2:'cycles',4:'studio',5:'measured',6:'lunar',7:'approach'}

def class_name(s,quality,index):
    return ('preview'if quality=='B'else 'master')+f'V6_{int(index):02}'

def command(s,quality,index,first,last):
    assert quality in ('B','C')and first<=last
    folder=class_name(s,quality,index)
    prefix=['python3','-B','retake_v6/serial.py','python3','-B']
    if s==2:
        return prefix+['retake_v6/scene02/run.py',folder,f'{first}-{last}',
                      'preview'if quality=='B'else 'final','1234']
    extra={4:['7'],5:[],6:['proxy'if quality=='B'else 'native'],7:['proxy'if quality=='B'else 'native']}
    return prefix+['retake_v6/shoot.py',str(s),folder,TOOLS[s],*extra[s],f'frames:{first}..{last}']

def snapshot(scene):
    chosen=[SRC/f'scene{scene:02}',SRC/'scene06']if scene==7 else [SRC/f'scene{scene:02}']
    files=[p for folder in chosen for p in folder.glob('*.py')]
    files.extend([SRC/'shoot.py',SRC/'serial.py'])
    return {str(p.relative_to(BASE)):digest(p)for p in sorted(files)}

def select(stage,index):
    shots=json.loads(TAKES.read_text())
    assert sorted(map(int,shots))==[2,4,5,6,7]
    for k,spec in shots.items():
        s=int(k)
        take=spec[stage]
        bounds=spec['range']
        assert 1<=take<=int(index)<=50 and len(bounds)==2
        yield s,take,*bounds

def run(stage,index,scenes):
    index=int(index)
    assert stage in ('B','C')and sys.flags.optimize==0
    directory=book(stage,index)
    directory.mkdir(exist_ok=True,parents=True)
    plan=dict(approvals=approvals(stage),table=json.loads(TAKES.read_text()),commands=[])
    for s,take,a,b in select(stage,index):
        cmd=command(s,stage,take,a,b)
        rec=dict(scene=s,number=take,first=a,last=b,cmd=cmd,scripts=snapshot(s))
        plan['commands'].append(rec)
    fn=directory/'shoot.json'
    if fn.exists():assert json.loads(fn.read_text())==plan,fn
    else:fn.write_text(json.dumps(plan,indent=2)+'\n')
    for rec in plan['commands']:
        s=rec['scene']
        if scenes and str(s)not in scenes:continue
        take=rec['number']
        if take<index:continue
        assert snapshot(s)==rec['scripts']
        print('BEGIN_REEL',stage,index,s,rec['cmd'],flush=True)
        start=time.monotonic()
        result=subprocess.run(rec['cmd'],cwd=BASE)
        print('END_REEL',stage,index,s,result.returncode,time.monotonic()-start,flush=True)
        result.check_returncode()
        assert snapshot(s)==rec['scripts']
        folder=OUT/f'scene{s:02}'/class_name(s,stage,take)
        for f in range(rec['first'],rec['last']+1):
            negative=folder/f'frames/{f:04}.png'
            assert digest(negative)==json.loads(negative.with_suffix('.json').read_text())['sha256']

if __name__=='__main__':run(*sys.argv[1:3],sys.argv[3:])
