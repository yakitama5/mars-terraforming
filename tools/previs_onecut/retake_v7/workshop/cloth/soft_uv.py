"""原UVで眼と眉を検査するため、採用候補の同時刻・同じ面の隅のUVだけを抽出する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent),str(HERE.parent/'cradle')]
from soft_config import STORE, SHOTS, sha, read
from scan import inspect_rig, np, head, pose, skin_bounce, fingers
import soft_light


def measure(env):
    assert sha(HERE/'soft_light.py')==read(STORE/'preflight.json')['complexion']
    head.install(env.shot)
    pose.apply(env.shot)
    skin_bounce.install(env.shot)
    soft_light.install(env.shot)
    for f in SHOTS:
        env.at(f)
        data = env.body.evaluated_get(env.shot.office.depsgraph).data
        uv, = [item for item in data.uv_layers if item.active_render]
        tex = np.empty((len(data.loops),2),'f')
        uv.uv.foreach_get('vector',tex.ravel())
        tri = inspect_rig.faces(data)
        loops = np.empty_like(tri)
        data.loop_triangles.foreach_get('loops',loops.ravel())
        with np.load(STORE/f'scan{f}.npz') as src:
            assert np.array_equal(tri,src['triangles'])
            keep = src['Portrait head'][tri].max(1)>.5
        assert fingers.measure(env.shot)==read(STORE/f'frames/{f:04}.json')['knuckle40']
        coords = tex[loops[keep]]*[-8192.,8192.]+[5250.,-6312.]
        assert np.isfinite(coords).all()
        np.savez_compressed(STORE/f'tex{f}.npz',selected=keep,coords=coords.astype('f'))
        print('VERIFIED',f,uv.name,len(coords),flush=True)


if __name__ == '__main__':
    inspect_rig.OUT = STORE
    inspect_rig.assemble(measure)
