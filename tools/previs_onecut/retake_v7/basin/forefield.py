"""V6で検査済みの穂の根元の位置と照合してから降下以降を再撮影する。"""
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock7 import BASE,OLD,OUT
sys.path.insert(0,str(BASE/'retake_v4/scene04'))
import launch04
from basis04 import sha

LAND=BASE/'assets/v4_retake_assets/scene02/motion01/stage.blend'


if __name__=='__main__':
    take,spec=sys.argv[1:]
    assert take.isidentifier()
    home=OUT/'basin'
    reference=OLD/'scene02/oat05/rail.json'
    dest=home/'oat05/rail.json'
    dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():
        shutil.copyfile(reference,dest)
    assert sha(dest)==sha(reference)
    folder=home/take
    folder.mkdir(exist_ok=True)
    if spec=='layout':
        subprocess.run(['blender','--background','--factory-startup','--disable-autoexec',str(LAND),'-t','4',
                        '--python-exit-code','1','-P',str(HERE/'reeds.py'),'--',str(folder),spec],check=True)
    else:
        assert os.environ['MARS_SERIAL_LOCK']==str(OLD/'cycles.lock')
        assert re.fullmatch(r'\d+(?:-\d+|(?:,\d+)*)',spec)
        assert all(371<=int(f)<=556 for f in re.split('[,-]',spec))
        launch04.LOCAL=HERE
        launch04.work('reeds',LAND,folder,[spec])
