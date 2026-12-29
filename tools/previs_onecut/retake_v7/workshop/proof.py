"""原画作成前のリグ検査。V6とV7を同じ評価面、同じ時刻で照合する。"""
from pathlib import Path
import argparse
import json
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]/'assets/v7_retake_assets/workshop'


def read(path):
    return json.loads(path.read_text())


def digest(rows):
    hold = [row for row in rows if 45 <= row['frame'] <= 130]
    transfer = [row for row in rows if 129 <= row['frame'] <= 177 and 'orientation' in row]
    assert len(transfer) == 49
    stats = dict(samples=len(rows), support={}, movement={}, direction={})
    stats['min_joint_margin_deg'] = min(
        arc['margin'] for row in rows for arc in row['arcs'].values())
    stats['max_self_crossings'] = max(row['self_count'] for row in rows)
    stats['max_body_crossings'] = max(row['through'] for row in rows)
    stats['max_finger_crossings'] = max(sum(row['hits'].values()) for row in rows)
    for key in rows[0]['gaps']:
        mm = [r['gaps'][key][0] for r in hold]
        stats['support'][key] = dict(min_mm=min(mm), max_mm=max(mm))
    for joint in transfer[0]['orientation']:
        q = np.array([row['orientation'][joint] for row in transfer])
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        dot = np.clip(np.abs((q[:-1]*q[1:]).sum(1)), 0., 1.)
        speed = np.degrees(2.*np.arccos(dot))
        stats['direction'][joint] = dict(
            max_deg_per_frame=speed.max().item(), max_change=np.abs(np.diff(speed)).max().item())
    for key in transfer[0]['tip']:
        uv = np.array([r['tip'][key]['uv'] for r in transfer])
        p = np.array([r['tip'][key]['world'] for r in transfer])
        first = np.linalg.norm(np.diff(uv, axis=0), axis=1)
        second = np.linalg.norm(np.diff(uv, 2, axis=0), axis=1)
        speed = np.linalg.norm(np.diff(p, axis=0), axis=1)*.03
        stats['movement'][key] = dict(
            max_px_per_frame=first.max().item(), max_delta_px_per_frame2=second.max().item(),
            max_m_s=speed.max().item(), uv_path=[[129+i, *v] for i,v in enumerate(uv.tolist())])
    return stats


def run(control, take):
    previous = read(control/'contacts.json')
    revised = read(take/'contacts.json')
    for name in ('chin_support.py', 'skin_bounce.py'):
        assert (take/name).read_bytes() == (HERE/name).read_bytes()
    expected = sorted(set(range(44, 181)) | set(np.arange(125., 174., .25)))
    assert [r['frame'] for r in previous] == [r['frame'] for r in revised] == expected
    old = digest(previous)
    now = digest(revised)
    for key in ('max_self_crossings', 'max_body_crossings', 'max_finger_crossings'):
        assert now[key] == 0, key
    assert now['min_joint_margin_deg'] > -.01
    for key in ('Thumb', 'Index'):
        assert 0. < now['support'][key]['min_mm'] < now['support'][key]['max_mm'] < .5
    for key in ('Mid', 'Ring', 'Pinky'):
        assert now['support'][key]['min_mm'] > 3.
    for row in revised:
        if row['frame'] >= 132:
            assert all(gap[0] > .5 for gap in row['gaps'].values()), row['frame']
    # つなぎ付近は元の指まで戻っていることを、3D座標と回転で確認。
    after = 173
    for a,b in zip(previous, revised, strict=True):
        if a['frame'] >= after:
            for k in a['tip']:
                assert np.allclose(a['tip'][k]['world'], b['tip'][k]['world'], rtol=0., atol=1.e-6)
            if 'orientation' in a:
                assert a['orientation'] == b['orientation']
    with np.load(control/'profile.npz') as a, np.load(take/'profile.npz') as b:
        assert np.array_equal(a['records'], b['records'])
        assert np.array_equal(a['triangles'], b['triangles'])
        frames = a['records'][:,0] >= after
        x, y = a['xyz'][frames], b['xyz'][frames]
        assert np.array_equal(x, y)
    result = dict(v6=old, v7=now, restored_from=after, restored_points_per_frame=x.shape[1],
                  restored_frames=x.shape[0])
    (take/'proof.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print('VERIFIED', len(expected), 'times,', x.shape[1], 'points', after, 'to', int(expected[-1]))
    print('GAPS', {k: [round(v, 3) for v in d.values()] for k,d in now['support'].items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('control')
    parser.add_argument('take')
    args = parser.parse_args()
    assert args.control.isidentifier() and args.take.isidentifier()
    run(ROOT/args.control, ROOT/args.take)
