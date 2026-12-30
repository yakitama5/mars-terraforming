"""図面の線幅のまま重なる間は正面を銀白に保ち、厚みが出てから奥面を寒色へ移す。"""
from pathlib import Path
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import HERE, BASE, OUT, ASSETS, load, write, sha
from lift8 import BOUNCE, Lift
from blocking8 import ease

RISE = 'Emerge01'
FIRST_RIB, LAST_RIB = 428,473
PICKS = (433,442,445,452,459,463,468,473)


class Foreshortened(Lift):
    def __init__(self,shot,take):
        from materials import Shader
        from workshop import drive
        assert take==RISE
        super().__init__(shot,BOUNCE)
        self.take = take
        self.chalk = []
        for frame in shot.build.frames:
            tree = frame.data.materials[0].node_tree
            s = Shader(tree)
            p, = [n for n in tree.nodes if n.type=='BSDF_PRINCIPLED']
            amount = s.value('Drawing white',0.)
            color = drive(p,'Emission Color')
            power = drive(p,'Emission Strength')
            silver = s.vec('MULTIPLY',color,(1.,1.226,1.643))
            s.set(p,Emission_Color=s.mix(amount,color,silver),
                  Emission_Strength=s.mul(power,s.add(1.,s.mul(.537,amount))))
            self.chalk.append(amount)
            assert all(link.is_valid for link in tree.links)
            tree.update_tag()

    def update(self,shot,k,row):
        result = super().update(shot,k,row)
        f = k-87
        assert FIRST_RIB<=f<=LAST_RIB
        # 線材が薄いうちは前と裏の光が同じ像に届く。起立角が24度を過ぎたら、
        # 露光中の角度を追って裏の減光を進め、five で Paper01 と同じ関係にする。
        tilt = row['launch']['degrees']
        weight = ease(f,FIRST_RIB,449.)*(1.-ease(tilt,23.92,63.79091))
        for control in self.chalk:
            control.default_value = weight
        result['phase'] *= 1.-weight
        for control in self.wires:
            control.default_value = result['phase']
        # まだ体積を持たない縦材の紙への回り込みを控え、上からの反射を先に落とす。
        result['reflection'] *= 1.-.81*weight
        self.sheet[0].default_value = result['reflection']
        lamp = shot.study.lamps['Print'][0]
        prior = result['light_ratio']
        ratio = prior-.279*weight
        assert .32<ratio<=1.
        lamp.data.energy *= ratio/prior
        row['lights'][lamp.name] = lamp.data.energy
        result.update(light_ratio=ratio,chalk=weight)
        return result


def launch(take,spec):
    from run import frames
    assert take==RISE
    chosen = tuple(frames(spec))
    assert len(chosen)==len(set(chosen)) and FIRST_RIB<=min(chosen)<=max(chosen)<=LAST_RIB
    recipe = load(OUT/BOUNCE/'settings8.json')
    for key,digest in recipe.items():
        assert sha(BASE/key)==digest
    path = OUT/take/'settings8.json'
    code = HERE/'reveal8.py'
    recipe[str(code.relative_to(BASE))] = sha(code)
    if path.is_file():
        assert load(path)==recipe
    else:
        write(path,recipe)
    sys.path.insert(0,str(BASE/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL = HERE
    source = ASSETS/'v4_retake_assets/scene03/motion01/land.blend'
    launch04.work('reveal8',source,OUT/take,['7','frames:'+spec])


if __name__=='__main__':
    assert os.environ.get('MARS_SERIAL_LOCK')==str(ASSETS/'v6_retake_assets/cycles.lock')
    if '--' in sys.argv:
        import takeoff8
        folder = Path(sys.argv[sys.argv.index('--')+1])
        assert folder==OUT/RISE
        previous = takeoff8.Lift
        try:
            takeoff8.Lift = Foreshortened
            takeoff8.expose(folder,RISE)
        finally:
            takeoff8.Lift = previous
    else:
        launch(*sys.argv[1:])
