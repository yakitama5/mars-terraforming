"""外装の縁が閉じるまで機体座標に固定した線材の受光方向を保つ。"""
from pathlib import Path
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import HERE, BASE, OUT, ASSETS, LAST, FIRST, load, write, sha
from lift8 import BOUNCE, STOP, Lift, plan

STAY = 'Keel01'
BEGIN, END = 503, LAST-FIRST+1
PROOF = (503,516,533,542,546,549)


class Held(Lift):
    def __init__(self, shot, take):
        assert take==STAY
        super().__init__(shot,BOUNCE)
        self.take = take

    def update(self, shot, k, row):
        from stage04 import FOOT
        f = k-87
        assert BEGIN<=f<=END and row['launch']['degrees']==90.
        if f<=STOP:
            result = super().update(shot,k,row)
        else:
            # 紙を離れた後は元のカメラと朝の受光を維持する。機体の倍率は
            # 実際の各時刻に従い、支点の位置・向きを同じ座標系で測る。
            axis = (0.,0.,1.)
            detail = plan(k,row,tuple(FOOT),axis,self.paper)
            amount,angle = self.sheet
            amount.default_value = 0.
            for socket,value in zip(angle.inputs,axis,strict=True):
                socket.default_value = value
            result = dict(take=self.take,**detail,reflection=0.,light_ratio=1.,
                          axis=list(axis),origin=list(FOOT))
        result['phase'] = 1.
        for control in self.wires:
            control.default_value = 1.
        return result


def launch(take,spec):
    from run import frames
    assert take==STAY
    chosen = tuple(frames(spec))
    assert len(chosen)==len(set(chosen)) and BEGIN<=min(chosen)<=max(chosen)<=END
    recipe = load(OUT/BOUNCE/'settings8.json')
    for key,digest in recipe.items():
        assert sha(BASE/key)==digest
    path = OUT/take/'settings8.json'
    code = HERE/'closing8.py'
    recipe[str(code.relative_to(BASE))] = sha(code)
    if path.is_file():
        assert load(path)==recipe
    else:
        write(path,recipe)
    sys.path.insert(0,str(BASE/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL = HERE
    source = ASSETS/'v4_retake_assets/scene03/motion01/land.blend'
    launch04.work('closing8',source,OUT/take,['7','frames:'+spec])


if __name__=='__main__':
    assert os.environ.get('MARS_SERIAL_LOCK')==str(ASSETS/'v6_retake_assets/cycles.lock')
    if '--' in sys.argv:
        import takeoff8
        folder = Path(sys.argv[sys.argv.index('--')+1])
        assert folder==OUT/STAY
        previous = takeoff8.Lift
        try:
            takeoff8.Lift = Held
            takeoff8.expose(folder,STAY)
        finally:
            takeoff8.Lift = previous
    else:
        launch(*sys.argv[1:])
