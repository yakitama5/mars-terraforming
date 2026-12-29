"""serial.py から起動。章内 1 始まりで S6:212,360;S7:1,40..43 のように指定。"""
import os
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent


def frames(spec):
    scenes={}
    for item in spec.split(';'):
        name,values=item.split(':')
        if name not in ('S6','S7') or name in scenes:raise ValueError(item)
        result=[]
        for part in values.split(','):
            m=re.fullmatch(r'([0-9]+)(?:(?:\.\.|-)([0-9]+))?',part)
            if m is None:raise ValueError(part)
            first,last=m.groups()
            if not 1<=int(first)<=int(last or first)<=(360 if name=='S6' else 115):
                raise ValueError(part)
            result.extend(range(int(first),int(last or first)+1))
        if len(set(result))!=len(result):raise ValueError(item)
        scenes[name]=result
    return scenes


def main(take,spec,quality):
    sys.path.insert(0,str(HERE.parent))
    from shoot import OUT,BASE,SOURCES,launch04
    assert os.environ['MARS_SERIAL_LOCK']==str(OUT/'cycles.lock')
    assert re.fullmatch('life31[A-Z][0-9]*',take) and quality=='final'
    shots=frames(spec)
    launch04.LOCAL=HERE
    for scene,job in ((6,'lunar'),(7,'approach')):
        if f'S{scene}' not in shots:continue
        sequence=','.join(map(str,shots[f'S{scene}']))
        launch04.work(job,BASE/'assets'/SOURCES[scene],OUT/f'scene{scene:02}'/take,
                      ['native','frames:'+sequence])


if __name__=='__main__':
    main(*sys.argv[1:])
