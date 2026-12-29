"""組立棟・海岸を含む2章を同じ実寸セットと時刻で撮影する。"""
from pathlib import Path
import os
import sys

import bpy

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
OLD=BASE/'assets/v6_retake_assets'
assert os.environ['MARS_SERIAL_LOCK']==str(OLD/'cycles.lock')
sys.path.insert(0,str(HERE))


def drawing(folder,spec):
    sys.path.insert(0,str(BASE/'retake_v6/scene04'))
    import studio
    from marine import Gulf
    shot=studio.fixed04.Fixed(bpy.context.scene,folder)
    place=shot.put
    gulf=Gulf(shot,folder)

    def update(k,group='frames'):
        row=place(k,group)
        if k>=575:
            row['quay']=gulf.update(k)
        return row

    shot.put=update
    studio.shoot(shot,folder,7,spec)


def start(folder,spec):
    sys.path.insert(0,str(BASE/'retake_v6/scene05'))
    import measured
    from marine import Gulf
    expose=measured.driver.shoot

    def shoot(shot,directory,frames):
        gulf=Gulf(shot,directory)
        place=measured.driver.update

        def update(sh,group,f):
            row=place(sh,group,f)
            row['quay']=gulf.update(636+f)
            return row

        measured.driver.update=update
        expose(shot,directory,frames)

    measured.driver.shoot=shoot
    measured.run(folder,spec)


if __name__=='__main__':
    target,chapter,selection=sys.argv[sys.argv.index('--')+1:][:3]
    assert chapter in ('4','5')
    (drawing if chapter=='4' else start)(Path(target),selection)
