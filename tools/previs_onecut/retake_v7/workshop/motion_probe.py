"""旧版と同じ照明・衣装・メッシュを組み、手の支持、解放、角速度を測る。"""
from pathlib import Path
import re, sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inspect_rig import (assemble, OUT, dump, camera, fingers, sample,
                         gaps_check, np, Matrix)
from mathutils.bvhtree import BVHTree
import chin_support as support
import skin_bounce


def surface(x, tri):
    idx, sub = np.unique(tri.ravel(), return_inverse=True)
    t = sub.reshape(-1, 3)
    return BVHTree.FromPolygons(x[idx].tolist(), t.tolist(), all_triangles=True)


def articulation(rig):
    """制約後の姿勢を親座標に戻す。支給の個別可動域に対する余裕も計測。"""
    results = {}
    for name in support.SUPPORT:
        bone = rig.pose.bones['L_'+name]
        limits = [c for c in bone.constraints if c.type == 'LIMIT_ROTATION']
        if name == 'Forearm':
            continue
        limit, = limits
        assert not limit.mute and limit.owner_space == 'LOCAL'
        basis = bone.bone.convert_local_to_pose(
            bone.matrix, bone.bone.matrix_local, parent_matrix=bone.parent.matrix,
            parent_matrix_local=bone.parent.bone.matrix_local, invert=True)
        e = np.degrees(tuple(basis.to_quaternion().to_euler('XYZ')))
        lo = np.degrees([limit.min_x, limit.min_y, limit.min_z])
        hi = np.degrees([limit.max_x, limit.max_y, limit.max_z])
        results[name] = dict(degrees=e.tolist(), margin=float(min((hi-e).min(), (e-lo).min())))
    return results


def audit(env):
    args = sys.argv[sys.argv.index('--')+1:]
    name = args[0]
    assert re.fullmatch(r'[a-zA-Z0-9]+', name)
    short = '--full' not in args
    folder = OUT/name
    folder.mkdir(exist_ok=False)
    src = Path(support.__file__)
    (folder/'chin_support.py').write_bytes(src.read_bytes())
    report = []
    if '--original' not in args:
        support.apply(env.shot)
        skin_bounce.install(env.shot)
        (folder/'skin_bounce.py').write_bytes(Path(skin_bounce.__file__).read_bytes())
    allow = lambda *groups: np.logical_or.reduce([np.char.startswith(env.tag, k) for k in groups])
    hand = allow('L_Hand', 'L_Index', 'L_Mid', 'L_Ring', 'L_Pinky', 'L_Thumb')
    arm = allow('L_Forearm', 'L_Upperarm')
    body = ~(hand | arm)
    tri = env.tri
    detailed = tri[hand[tri].all(1)]
    rest = tri[body[tri].all(1)]
    select = hand | arm | env.groups['Head'] | allow('Spine', 'R_Hand', 'R_Forearm')
    subset, compact = np.unique(tri[select[tri].all(1)].reshape(-1), return_inverse=True)
    visible = []
    records = []
    dates = [48, 53, 57, 64, 73, 81, 87, 94, 103, 111, 120, 124, 127, 128]
    if short:
        dates += list(range(129, 161)) + [162, 165, 168, 172, 177]
    else:
        dates = sorted(set(range(44, 181)) | set(np.arange(125., 174., .25)))
    for f in dates:
        at = int(f)
        env.at(float(f))
        x, _, gaps, trees = sample(env.body, env.shot, fingers, env.groups, env.parts,
                                   Matrix.Identity(4))
        hits = gaps_check(x, env.parts, trees)
        centered = x-x[detailed[0, 0]]
        glove = surface(centered, detailed)
        overlaps = [(i,j) for i,j in glove.overlap(glove)
                    if i<j and not set(detailed[i]).intersection(detailed[j])]
        cross = glove.overlap(surface(centered, rest))
        row = dict(frame=float(f), gaps=gaps, hits=hits,
                   self_count=len(overlaps), through=len(cross), tip={})
        rig = env.rig.evaluated_get(env.shot.office.depsgraph)
        row['arcs'] = articulation(rig)
        view, focal = camera(at)
        for digit in ('Thumb', 'Index', 'Mid', 'Ring', 'Pinky', 'Hand'):
            key = 'L_'+digit+('3' if digit!='Hand' else '')
            pos = x[env.tag==key].mean(0)
            cam = view[:3,:3]@pos+1000*view[:3,3]
            screen = [640,360]+[1,-1]*cam[:2]*focal/-cam[2]
            row['tip'][digit] = dict(world=pos.tolist(), uv=screen.tolist())
        if at==f:
            viewdata = (x[subset]@view[:3,:3].T+1000*view[:3,3]).astype('f')
            visible.append(viewdata)
            records.append([int(f),focal])
            row['orientation'] = {k:list((rig.matrix_world@rig.pose.bones['L_'+k].matrix).to_quaternion())
                                  for k in (*support.SUPPORT,'Hand')}
        report.append(row)
        print('CONTACT', f, np.round([v[0] for v in gaps.values()], 3).tolist(), hits,
              len(overlaps), len(cross), np.round(row['tip']['Index']['uv'], 1), flush=True)
    dump(folder/'contacts.json', report)
    np.savez_compressed(folder/'profile.npz', xyz=np.stack(visible), triangles=compact.reshape(-1, 3),
                        tags=env.tag[subset], records=records)


if __name__ == '__main__':
    assemble(audit)
