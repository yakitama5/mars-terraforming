"""第1章。第6版の撮影機に帰路と同じ船体の材質を付ける。"""
from pathlib import Path
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from takes import HERE, REF, SILVER, STORE, V6, frames

sys.path.insert(0, str(V6 / 'cladding32'))
import silver
import coatings


original = silver.clothe
seal = silver.seal


def finish(sc):
    proof = original(sc)
    proof['hull'] = coatings.install(sc.objects, silver.shuttle, 1)
    return proof


def receipt(path, row):
    if path.name == 'recipe.json':
        files = (*coatings.scripts(), HERE / 'leaving.py')
        row['scripts'].update({str(p.relative_to(silver.BASE)): silver.digest(p) for p in files})
    return seal(path, row)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    silver.clothe, silver.seal = finish, receipt
    scene = silver.bpy.context.scene
    if args == ['test']:
        out = coatings.survey() / SILVER
        out.mkdir(parents=True, exist_ok=True)
        _, _, info = silver.prepare(scene, out)
        seal(out / 'coatings.json', info['hull'])
        print('VERIFIED S1', len(info['hull']['bounds']))
    else:
        assert os.environ['MARS_SERIAL_LOCK'] == str(REF / 'cycles.lock')
        dest = Path(args[0])
        assert dest.parents[1] == STORE and dest.name == SILVER
        assert args[2:] == ['--cycles-device', 'METAL']
        silver.render(scene, dest, frames(SILVER, args[1]))
