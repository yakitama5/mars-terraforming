"""Cloth01と同じ座標・連続性検査をCloth02で行う。旧検査票は読み取り専用。"""
from pathlib import Path
import importlib.util
import shutil
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from soft_config import HERE, FIRST, STORE, SHOTS, sha, read, write


def main():
    job = sys.argv[sys.argv.index('--')+1]
    assert job in ('check','continuity','shutter')
    STORE.mkdir(exist_ok=True)
    spec = importlib.util.spec_from_file_location('_material_'+job,HERE/(job+'.py'))
    task = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(task)
    import soft_light
    task.STORE = task.inspect_rig.OUT = STORE
    task.textile = soft_light
    if job == 'check':
        for f in SHOTS:
            p = FIRST/f'scan{f}.npz'
            target = STORE/p.name
            if not target.exists():
                shutil.copyfile(p,target)
            assert sha(p)==sha(target)
    task.inspect_rig.assemble(task.diagnose if job=='check' else task.verify)
    output = STORE/('preflight.json' if job=='check' else job+'.json')
    data = read(output)
    assert data['shader']==sha(HERE/'textile.py')
    data['complexion'] = sha(HERE/'soft_light.py')
    data['weights'] = soft_light.FaceResponse.weights
    write(output,data)


if __name__ == '__main__':
    main()
