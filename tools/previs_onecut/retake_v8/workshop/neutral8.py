"""朝だけ旧露光が32サンプルになる7枚。線材以外の差を除くため同じ44で対照も露光する。"""
from pathlib import Path
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import HERE, BASE, OUT, ASSETS, load, write, sha
from closing8 import STAY, Held, END
from lift8 import STOP

CONTROL = 'Prior01'


class Prior(Held):
    def update(self, shot, k, row):
        assert STOP<k-87<=END
        result = super().update(shot,k,row)
        for control in self.wires:
            control.default_value = 0.
        result['phase'] = 0.
        return result


def launch(take,spec):
    from run import frames
    assert take==CONTROL
    chosen = tuple(frames(spec))
    assert len(chosen)==len(set(chosen)) and STOP<min(chosen)<=max(chosen)<=END
    recipe = load(OUT/STAY/'settings8.json')
    for key,digest in recipe.items():
        assert sha(BASE/key)==digest
    path = OUT/take/'settings8.json'
    code = HERE/'neutral8.py'
    recipe[str(code.relative_to(BASE))] = sha(code)
    if path.is_file():
        assert load(path)==recipe
    else:
        write(path,recipe)
    sys.path.insert(0,str(BASE/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL = HERE
    source = ASSETS/'v4_retake_assets/scene03/motion01/land.blend'
    launch04.work('neutral8',source,OUT/take,['7','frames:'+spec])


if __name__=='__main__':
    assert os.environ.get('MARS_SERIAL_LOCK')==str(ASSETS/'v6_retake_assets/cycles.lock')
    if '--' in sys.argv:
        import closing8, takeoff8
        folder = Path(sys.argv[sys.argv.index('--')+1])
        assert folder==OUT/CONTROL
        previous = takeoff8.Lift
        try:
            closing8.STAY = CONTROL
            takeoff8.Lift = Prior
            takeoff8.expose(folder,CONTROL)
        finally:
            closing8.STAY = STAY
            takeoff8.Lift = previous
    else:
        launch(*sys.argv[1:])
