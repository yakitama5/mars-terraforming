"""本編の画角外から、支持金具と散水口を高所の点検位置で補足する。"""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import stage
import launch_checks
import shoot05


ANGLES={
    220: ((-1.35,13.69,7.82),(-5.1,7.58,1.56),44.),
    221: ((2.1,15.42,6.42),(5.1,7.45,1.61),42.),
    239: ((-12.13,14.58,9.81),(-6.63,6.96,3.84),55.),
    244: ((15.28,-18.,12.15),(6.92,-6.72,4.12),61.),
    248: ((7.94,17.,8.23),(6.46,6.65,3.8),46.),
    250: ((-16.9,-15.2,9.63),(-6.9,-6.4,3.85),54.),
}


if __name__=='__main__':
    mode,path,frames=sys.argv[sys.argv.index('--')+1:][:3]
    if (mode!='inspect' or not Path(path).name.startswith('s05_macro_lens')
            or not set(map(int,frames.split(','))).issubset(ANGLES)):
        raise ValueError('点検カメラは検査専用')
    launch_checks.MACROS.update(ANGLES)
    shoot05.Shot.scripts=[*shoot05.Shot.scripts,'inspection05.py']
    stage.main()
