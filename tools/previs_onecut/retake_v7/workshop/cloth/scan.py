"""撮影側と反対側の光の当たり方を分ける前に、部位別の属性と写る面積を調べる。"""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
THIS = Path(__file__).resolve().parent
sys.path[:0] = [str(THIS), str(THIS.parent), str(THIS.parent/'cradle')]
from cloth_config import STORE, ORIGINAL, SHOTS, write, read
import inspect_rig
from inspect_rig import np, fingers, camera
import pose
import skin_bounce
from portrait41 import head


def fields(mesh, *keys):
    return {k: fingers.read(mesh, k) for k in keys}


def diagnose(env):
    import bpy
    body = env.body
    head.install(env.shot)
    pose.apply(env.shot)
    skin_bounce.install(env.shot)
    meta = dict(attributes={k.name:[k.domain, k.data_type] for k in body.data.attributes},
                shaders={}, frames=list(SHOTS))
    for obj in (body, env.sc.objects['Brushed hair'], env.sc.objects[fingers.BAND]):
        tree = obj.active_material.node_tree
        shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED' and n.label != 'NB middle dermis')
        sockets = {}
        for inp in shader.inputs:
            v = inp.default_value
            sockets[inp.name] = (inp.links[0].from_node.name if inp.is_linked
                                 else list(v) if hasattr(v, '__len__') else float(v))
        meta['shaders'][obj.name] = dict(material=obj.active_material.name, inputs=sockets,
                                        nodes=len(tree.nodes), vertices=len(obj.data.vertices))
    original = body.data
    names = [g.name for g in body.vertex_groups]
    tags = np.array([names[max(v.groups, key=lambda a:a.weight).group] if v.groups else ''
                     for v in original.vertices])
    rest = fields(original, 'NB rest', 'Cuff weave', 'Bench arm', 'S04_HairZone', 'Portrait head', 'K40 skin')
    rest['tags'] = tags
    rest['triangles'] = inspect_rig.faces(original)
    rest['normals'] = np.array([v.normal[:] for v in original.vertices])
    np.savez_compressed(STORE/'rest.npz', **rest)
    write(STORE/'material.json', meta)
    for f in SHOTS:
        env.at(f)
        shot = env.shot
        mesh = env.body.evaluated_get(shot.office.depsgraph)
        world = np.array(mesh.matrix_world)
        points = fingers.read(mesh.data, 'position')
        view, focal = camera(f)
        pos = (points @ world[:3, :3].T+world[:3, 3]) @ view[:3, :3].T+view[:3, 3]
        attrs = fields(mesh.data, 'Cuff weave', 'NB rest', 'Bench arm', 'S04_HairZone',
                       'Portrait head', 'K40 skin')
        assert len(pos) == len(env.tag)
        geometry = fingers.measure(shot)
        assert geometry == read(ORIGINAL/f'frames/{f:04}.json')['knuckle40']
        # Blender が動く四角面の対角を再選択するので、三角形も当該時刻のものを保存。
        np.savez_compressed(STORE/f'scan{f}.npz', xyz=(pos*1000.).astype('f'), focal=focal,
                            tags=env.tag, triangles=inspect_rig.faces(mesh.data), **attrs)
        print('VERIFIED', f, len(pos), flush=True)


if __name__ == '__main__':
    STORE.mkdir(exist_ok=True)
    inspect_rig.OUT = STORE
    inspect_rig.assemble(diagnose)
