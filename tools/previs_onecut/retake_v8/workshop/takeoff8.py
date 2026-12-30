"""V6の紙の筆圧とV7の岸壁を再構成し、同じ骨格を夜と朝の両方で露光する。"""
from pathlib import Path
import os
import runpy
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import BASE, ASSETS, HERE, OUT, load, write, sha
from lift8 import START, STOP, RIBS, BOUNCE, Lift
from camera8 import Aperture, exposure


def expose(folder, take):
    sys.path.insert(0,str(BASE/'retake_v6'))
    from still67 import reading
    prior = reading.isolate

    def install(shot):
        prior(shot)
        sys.path.insert(0,str(BASE/'retake_v7/cape'))
        from marine import Gulf
        gulf = Gulf(shot,folder)
        lens = Aperture(shot)
        craft = Lift(shot,take)
        previous = shot.put

        def update(k, group='frames'):
            assert group=='frames'
            lens.mute(False)
            row = previous(k,group)
            if k>=575:
                row['quay'] = gulf.update(k)
            plan = row['lift8'] = craft.update(shot,k,row)
            actual = lens.set(k,row,plan)
            exposure(shot,row)
            print('VERIFIED lift8',k,actual['focus_m'],actual['fstop'],plan['reflection'],flush=True)
            return row

        shot.put = update

    try:
        reading.isolate = install
        runpy.run_path(str(BASE/'retake_v6/still86/leader25.py'),run_name='__main__')
    finally:
        reading.isolate = prior


def launch(take, spec):
    # Blender 内では v3/encode が v3/run の BASE を使う。同名の撮影側は親プロセスだけで読む。
    from run import frames
    assert take in (RIBS,BOUNCE)
    chosen = tuple(frames(spec))
    assert START<=min(chosen)<=max(chosen)<=STOP and len(set(chosen))==len(chosen)
    files = [HERE/n for n in ('library8.py','blocking8.py','camera8.py','lift8.py','run.py','takeoff8.py')]
    files += [BASE/n for n in ('v3/erection.py','v3/projection.py','retake_v7/cape/marine.py',
                               'retake_v7/cape/quay.py','retake_v4/scene04/launch04.py')]
    path = OUT/take/'settings8.json'
    recipe = {str(p.relative_to(BASE)):sha(p) for p in files}
    if path.is_file():
        assert load(path)==recipe
    else:
        write(path,recipe)
    sys.path.insert(0,str(BASE/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL = HERE
    source = ASSETS/'v4_retake_assets/scene03/motion01/land.blend'
    launch04.work('takeoff8',source,OUT/take,['7','frames:'+spec])


if __name__=='__main__':
    assert os.environ.get('MARS_SERIAL_LOCK')==str(ASSETS/'v6_retake_assets/cycles.lock')
    if '--' in sys.argv:
        folder = Path(sys.argv[sys.argv.index('--')+1])
        assert folder.parent==OUT
        expose(folder,folder.name)
    else:
        launch(*sys.argv[1:])
