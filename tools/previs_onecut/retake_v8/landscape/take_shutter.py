"""腕と投げ槍。振り抜きの最大速度から露光サンプル数を決める。"""
import argparse
import shutil
import subprocess

import plates as p

SAVE = p.OUT/'shutter'
START,END = 927,1079
PROBES = (1048,1049,1046,1008,967,934,1039,1051,1060,1078)


def run(probes):
    source = p.V4/'scene02/motion01/stage.blend'
    cfg = p.read(p.OUT/'projection/run.json')
    assert p.sha(source)==cfg['source']
    available = {row['G']:row for row in cfg['rows']}
    assert set(range(START,END+1))<=available.keys()
    order = list(PROBES)
    if not probes:
        order.extend(g for g in range(START,END+1) if g not in PROBES)
    cfg['rows'] = [available[g] for g in order]
    cfg['code']['shutter.py'] = p.sha(p.HERE/'shutter.py')
    setup = SAVE/'config.json'
    p.save(setup,cfg)
    command = [shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender',
               '--factory-startup','--disable-autoexec','-b',source,'-t','3',
               '--python-exit-code','1','-P',p.HERE/'shutter.py','--',setup]
    with (SAVE/'exposure.log').open('a') as report:
        subprocess.run(command,stdout=report,stderr=subprocess.STDOUT,check=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probes',action='store_true')
    run(parser.parse_args().probes)
