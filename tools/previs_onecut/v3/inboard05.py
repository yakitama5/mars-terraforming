"""南側の支点を散水面の内側、接触高さから観察。本編の散水、露光内の動きは残す。"""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import stage
import launch_checks
import shoot05

VIEWS={
    244: ((1.72,-8.05,3.78),(5.62,-5.72,3.98),28.),
    248: ((1.72,-8.05,3.78),(5.72,-5.78,3.98),28.),
    249: ((-1.72,-8.05,3.78),(-5.72,-5.78,3.98),28.),
    250: ((-1.72,-8.05,3.78),(-5.72,-5.78,3.98),28.),
}


if __name__=='__main__':
    mode,path,frames=sys.argv[sys.argv.index('--')+1:][:3]
    if (mode!='inspect' or not Path(path).name.startswith('s05_macro_inboard')
            or not set(map(int,frames.split(','))).issubset(VIEWS)):
        raise ValueError('内側の点検カメラは検査専用')
    launch_checks.MACROS.update(VIEWS)
    shoot05.Shot.scripts=[*shoot05.Shot.scripts,'inboard05.py']
    stage.main()
