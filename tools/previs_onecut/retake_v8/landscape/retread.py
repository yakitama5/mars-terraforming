"""V4からV7までの撮影時計で、旧版の明るい土煙を除いた原画を同じアングルから撮る。"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

import plates as p

FIRST = 895
LAST = 1168
CHAPTERS = {'oat':(FIRST,916),'run':(917,1081),'exit':(1082,1084),'dusk':(1085,LAST)}
TAPE = 'Bed01'


def launch(tape, selection):
    assert tape.isalnum() and Path(os.environ['MARS_SERIAL_LOCK'])==p.V6/'cycles.lock'
    dest = p.OUT/tape
    dest.mkdir(parents=True,exist_ok=True)
    keys = {name:p.sha(p.HERE/name) for name in ('clean_ground.py','measure.py','retread.py')}
    for group,(low,high) in CHAPTERS.items():
        requested = [g for g in selection if low<=g<=high]
        if not requested:
            continue
        src = p.V4/('scene03/motion01/land.blend' if group=='dusk' else 'scene02/motion01/stage.blend')
        blend = p.sha(src)
        rows = []
        for g in requested:
            path = p.record(g)
            shot = p.read(path)
            raw = path.with_suffix('.png')
            assert p.sha(raw)==shot['sha256']
            camera = shot['camera']
            t = camera.get('stage',camera['frame'])
            output = dest/f'{g:04}.png'
            receipt = output.with_suffix('.json')
            if receipt.exists():
                done = p.read(receipt)
                assert done['G']==g and done['code']==keys and done['blend']==blend
                assert done['camera']==p.sha(path) and done['base']==shot['sha256']
                assert done['source']==p.sha(output)
                if done['blades'] is not None:
                    assert done['blades']==p.sha(output.with_suffix('.npz'))
                continue
            rows.append(dict(G=g,stage=t,camera=camera,metadata=p.sha(path),
                             raw=shot['sha256'],path=str(raw.relative_to(p.BASE))))
        if not rows:
            continue
        setup = dest/f'{group}.json'
        p.save(setup,dict(take=tape,name=group,blend=blend,code=keys,rows=rows))
        command = [shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender',
                   '--factory-startup','--disable-autoexec','-b',src,'-t','4',
                   '--python-exit-code','1','-P',p.HERE/'clean_ground.py','--',setup,'--cycles-device','METAL']
        print(group,len(rows),flush=True)
        with (dest/f'{group}.log').open('a') as log:
            subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('subset')
    cli.add_argument('--tape',default=TAPE)
    args = cli.parse_args()
    if args.subset=='all':
        selected = list(range(FIRST,LAST+1))
    elif args.subset in CHAPTERS:
        a,b = CHAPTERS[args.subset]
        selected = list(range(a,b+1))
    else:
        selected = []
        for entry in args.subset.split(','):
            a,_,b = entry.partition('..')
            selected.extend(range(int(a),int(b or a)+1))
    assert selected and FIRST<=min(selected)<=max(selected)<=LAST and len(set(selected))==len(selected)
    launch(args.tape, selected)
