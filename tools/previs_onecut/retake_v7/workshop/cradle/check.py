"""Support02 と同じ時刻、同じ視線の顎の輪郭と腕の軌道を確認する。"""
import json
from pathlib import Path
import sys

import cv2
import numpy as np

from run import PROOF, HERE, STORE, sha
from cloth_check import audit as cloth
sys.path.insert(0, str(HERE.parent))
from motion_sheet import front, sheet
from proof import digest

PRIOR = STORE.parent/'proof02'
TIMES = sorted(set(range(44, 181)) | set(np.arange(125., 174., .25)))


def read(path):
    return json.loads(path.read_text())


def motion(rows):
    sel = [r for r in rows if 143 <= r['frame'] <= 152 and 'orientation' in r]
    result = {}
    for name in ('Forearm', 'Hand', 'Index3', 'Thumb3'):
        q = np.array([r['orientation'][name] for r in sel])
        q /= np.linalg.norm(q, axis=1)[:, None]
        dot = np.clip(np.abs((q[:-1]*q[1:]).sum(1)), 0., 1.)
        speed = np.degrees(2.*np.arccos(dot))
        result[name] = dict(peak=float(speed.max()), mean=float(speed.mean()),
                            acceleration=float(np.abs(np.diff(speed)).max()))
    return result


def geometry(arms):
    bases = read(STORE.parent/'baseline.json')
    elbows = read(PROOF/'elbow.json')
    assert [r['frame'] for r in elbows] == TIMES
    elbow_error = []
    sleeve = []
    lengths = [r['forearm_length_mm'] for r in elbows]
    desk = [r['table_mm'] for r in elbows if r['table_mm'] is not None]
    paper = [r['paper_mm'] for r in elbows if r['paper_mm'] is not None]
    assert min(desk) > 0. and min(paper) > 0.
    checked = 0
    for r in arms:
        f = r['frame']
        if str(f) in bases:
            before = np.array(bases[str(f)]['bones']['L_Forearm']['matrix'])[:3, 3]*1000.
            elbow_error.append(np.linalg.norm(before-r['elbow_mm']))
        if 'geometry' in r:
            current = r['geometry']
            ref = read(STORE.parent/f'native_check/{f:04}.json')
            assert current['flips'] == 0
            same = ['pen', 'rule', 'band']
            if f >= 165:
                same.append('body')
            for k in same:
                assert ref['sha256'][k] == current['sha256'][k], (f, k)
            for k in ('chin', 'pen', 'rule', 'band'):
                assert current['contacts'][k]['hits_after'] == 0
            assert current['linen']['intersections'] == current['linen']['self_hits'] == 0
            sleeve.append(current['linen']['gap_mm'])
            checked += 1
    assert checked == 133
    assert len(elbow_error) == len(bases) and max(elbow_error) < .02
    assert np.ptp(lengths) < .03
    return dict(elbow_samples=len(elbow_error), elbow_max_error_mm=float(max(elbow_error)), arm_samples=len(elbows),
                forearm_variation_mm=float(np.ptp(lengths)), forearm_mean_mm=float(np.mean(lengths)),
                sleeve_min_mm=min(sleeve), arm_desk_min_mm=min(desk, default=None),
                arm_paper_min_mm=min(paper, default=None), independent_geometry=checked)


def outline(a, z, arms):
    # 顎の接点から上35mm・下10mmの範囲で、撮影側から隠れた顔の面積を測る。
    # 左端から15mm幅に限定して、口元や見切れた耳の影響を切り離す。
    levels = {}
    panels = []
    assert np.array_equal(a['triangles'], z['triangles'])
    assert np.array_equal(a['tags'], z['tags'])
    assert np.array_equal(a['records'], z['records'])
    tri, records, tags = z['triangles'], z['records'], z['tags']
    hand = np.char.startswith(tags, 'L_')
    head = tags == 'Head'
    face = tri[head[tri].all(1)]
    fingers = tri[hand[tri].all(1)]
    before, after = a['xyz'], z['xyz']
    assert np.array_equal(before[records[:, 0] >= 165], after[records[:, 0] >= 165])
    assert np.array_equal(before[:, head], after[:, head])
    selected = (67, 87, 120, 129)
    for f in selected:
        j = int(np.flatnonzero(records[:, 0] == f)[0])
        focal = records[j, 1]
        image = read(STORE.parent/f'Support02/frames/{f:04}.json')
        view = np.linalg.inv(np.array(image['camera']['camera_world']))
        point = np.array(arms[f]['Index']['point_mm'])
        xyz = view[:3, :3] @ point+1000*view[:3, 3]
        center = [640, 360]+np.array([1, -1])*xyz[:2]*focal/-xyz[2]
        px = focal/-xyz[2]
        zoom = 4
        x0, y0 = center-[42, 64]
        w, h = 88*zoom, 104*zoom
        pair = []
        named = {}
        for name, points in (('Support02', before[j]), ('Cradle01', after[j])):
            x, y, d = points.T
            projected = np.stack(((640-x0-focal*x/d)*zoom, (360-y0+focal*y/d)*zoom, -d), axis=1)
            head_depth = front.surfaces(projected, face, w, h)[0]
            finger_depth = front.surfaces(projected, fingers, w, h)[0]
            occupied = np.isfinite(head_depth)
            wall = np.argmax(occupied, axis=1)
            height = (64.-(np.arange(h)+.5)/zoom)/px
            region = ((height >= -10.) & (height <= 35.))[:, None] & occupied
            region &= np.arange(w)[None, :] < wall[:, None]+15.*px*zoom
            blocked = finger_depth < head_depth
            assert region.sum() > 0
            visible = float((region & ~blocked).sum()/region.sum())
            named[name] = visible
            img = np.zeros((h, w, 3), 'u1')
            img[occupied] = (86, 86, 86)
            img[blocked] = (171, 132, 86)
            img[region & ~blocked] = (131, 222, 166)
            img[region & blocked] = (102, 122, 245)
            img = cv2.resize(img, (220, 260), interpolation=cv2.INTER_AREA)
            cv2.putText(img, f'{name}  F{f}   {100*visible:.1f}%', (5, 21), 0, .45, (244, 244, 244), 1, cv2.LINE_AA)
            pair.append(img)
        levels[f] = named
        panels.append(np.hstack(pair))
    assert cv2.imwrite(str(STORE/'jaw.png'), np.vstack([np.hstack(panels[:2]), np.hstack(panels[2:])]))
    return levels


def main():
    old = read(PRIOR/'contacts.json')
    new = read(PROOF/'contacts.json')
    assert [r['frame'] for r in old] == [r['frame'] for r in new] == TIMES
    assert sha(PROOF/'chin_support.py') == sha(HERE/'pose.py')
    assert sha(PROOF/'hem.py') == sha(HERE/'hem.py')
    assert sha(PROOF/'skin_bounce.py') == sha(HERE.parent/'skin_bounce.py')
    older, newer = digest(old), digest(new)
    result = dict(samples=len(new), pose=sha(HERE/'pose.py'), hem=sha(HERE/'hem.py'), Support02=older, Cradle01=newer,
                  turn_144_152=dict(Support02=motion(old), Cradle01=motion(new)))
    collisions = max(newer[k] for k in ('max_self_crossings', 'max_body_crossings', 'max_finger_crossings'))
    result['max_collisions'] = collisions
    assert collisions == 0
    assert newer['min_joint_margin_deg'] > .01
    assert 0. < newer['support']['Index']['min_mm'] < newer['support']['Index']['max_mm'] < .5
    for k in ('Thumb', 'Mid', 'Ring', 'Pinky'):
        assert newer['support'][k]['min_mm'] > 3.
    assert min(v[0] for r in new if r['frame'] >= 132 for v in r['gaps'].values()) > .5
    arms = read(PROOF/'arm.json')
    arm = {r['frame']: r for r in arms}
    assert sorted(arm) == list(range(44, 181))
    assert all(arm[f]['Index']['bone'] == 'L_Index2' for f in range(45, 131))
    slopes = [arm[f]['Index']['downward'] for f in range(45, 131)]
    assert min(slopes) > .35
    result['index_downward'] = dict(minimum=min(slopes), maximum=max(slopes))
    turn = result['turn_144_152']
    for k in ('peak', 'mean', 'acceleration'):
        assert turn['Cradle01']['Hand'][k] < turn['Support02']['Hand'][k]
    for k in ('max_deg_per_frame', 'max_change'):
        assert newer['direction']['Hand'][k] <= older['direction']['Hand'][k]+1.e-3
    result['arm'] = geometry(arms)
    result['cloth'] = cloth()
    assert result['cloth']['flips'] == 0
    assert result['cloth']['lateral_max_mm'] < .02 and result['cloth']['least_mm'] > -.02
    assert result['cloth']['minimum_area_ratio'] > .4
    with np.load(PRIOR/'profile.npz') as a, np.load(PROOF/'profile.npz') as z:
        result['jaw_visible'] = outline(a, z, arm)
    print('VERIFIED', len(new), result['arm'], result['jaw_visible'], flush=True)
    sheet(PROOF, [57, 67, 87, 120, 129, 132, 135, 138, 141, 144, 146, 148, 150, 152, 154, 158,
                  161, 165, 169, 173], 'motion')
    sheet(PROOF, [67, 87, 120, 129, 135, 141, 148, 158], 'reverse', True)
    result['checks'] = {str(p.relative_to(STORE)): sha(p) for p in (
        PROOF/'contacts.json', PROOF/'arm.json', PROOF/'elbow.json', PROOF/'cloth.json',
        PROOF/'profile.npz', STORE/'jaw.png', PROOF/'motion.png', PROOF/'reverse.png')}
    extra = PROOF/'subframe.json'
    if extra.is_file():
        sub = read(extra)
        all_times = {r['frame'] for r in arms if 'geometry' in r}
        assert all_times.isdisjoint({r['frame'] for r in sub['additional']})
        all_times.update(r['frame'] for r in sub['additional'])
        assert sorted(all_times) == TIMES
        result['subframe'] = sub['summary']
        assert result['subframe']['samples'] == len(TIMES)
        assert max(result['subframe']['max_crossings'].values()) == 0
        assert result['subframe']['max_flips'] == result['subframe']['max_sleeve_intersections'] == 0
        assert result['subframe']['max_sleeve_self_hits'] == 0
        assert min(result['subframe'][k] for k in ('sleeve_min_mm', 'sleeve_desk_min_mm',
                                                  'fingers_desk_min_mm')) > 0.
        result['checks'][str(extra.relative_to(STORE))] = sha(extra)
    order_file = PROOF/'permutation.json'
    if order_file.is_file():
        auto = read(PROOF/'automatic.json')
        order = read(PROOF/'order.json')
        perm = read(order_file)
        assert len(auto) == len(perm['frames']) == 133
        assert perm['order'] == sha(PROOF/'order.npz')
        assert all(sha(STORE/p) == value for p, value in order['checks'].items())
        assert all(item['max_error_mm'] == 0. and item['oriented_triangles_equal']
                   for item in order['rows'])
        for item, restored in zip(auto, perm['frames'], strict=True):
            assert item['frame'] == restored['frame']
            fixed = arm[item['frame']]['geometry']
            assert {**item['sha256'], **restored['restored']} == fixed['sha256']
        result['cuff_order'] = dict(samples=133, topology_checks=order['samples'],
                                    positions_restored=True, topology_frames=order['frames'])
        for source in (PROOF/'automatic.json', order_file, PROOF/'order.json', PROOF/'order.npz'):
            result['checks'][str(source.relative_to(STORE))] = sha(source)
    payload = json.dumps(result, indent=2, allow_nan=False)+'\n'
    (PROOF/'result.json').write_text(payload)
    (STORE/'proof.json').write_text(payload)


if __name__ == '__main__':
    main()
