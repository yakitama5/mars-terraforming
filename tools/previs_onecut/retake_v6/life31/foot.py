"""背嚢と同時に左6歩目だけを変更する別テイク。"""
from pathlib import Path
import os
import re
import sys

HERE=Path(__file__).resolve().parent


def work(title,spec,quality):
    sys.path[:0]=[str(HERE),str(HERE.parent)]
    from run import frames
    from shoot import OUT,BASE,SOURCES,launch04
    assert os.environ['MARS_SERIAL_LOCK']==str(OUT/'cycles.lock')
    assert re.fullmatch('foot31[A-Z][0-9]*',title) and quality=='final'
    shots=frames(spec)
    launch04.LOCAL=HERE
    for scene in (6,7):
        if f'S{scene}' not in shots:continue
        sequence=','.join(map(str,shots[f'S{scene}']))
        launch04.work('foot',BASE/'assets'/SOURCES[scene],OUT/f'scene{scene:02}'/title,
                      ['native','frames:'+sequence])


def mount():
    import runpy
    sys.path.insert(0,str(HERE))
    import seam31,scree
    folder=Path(sys.argv[sys.argv.index('--')+1])
    job={'scene06':'lunar','scene07':'approach'}[folder.parent.name]
    base=seam31.setup
    def setup(original,entry):
        scope=base(original,entry)
        scree.install(scope)
        return scope
    seam31.setup=setup
    runpy.run_path(str(HERE/f'{job}.py'))


if __name__=='__main__':
    if '--' in sys.argv:mount()
    else:work(*sys.argv[1:])
