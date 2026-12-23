"""審査後の撮影条件、接続検査、原画、映像が同一版か検証する。"""
import hashlib
import json
import subprocess
from pathlib import Path


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as src:
        for block in iter(lambda:src.read(2048*1024),b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text())


def measure(script,folder):
    """投影・衝突検査のNumpyは描画と同じBlender同梱版を使う。"""
    from run import BLENDER,HERE,OUT
    if folder.parent.resolve()!=OUT.resolve():
        raise ValueError('原画の配置を確認する')
    python=Path(BLENDER).parents[1]/'Resources/5.3/python/bin/python3.13'
    subprocess.run([python,HERE/script,folder.name],check=True,stdout=subprocess.DEVNULL)


def workshop_checks(room,water,joints):
    limits=room['distances_mm']
    rows=joints['rows']
    if (room['verdict']!='PASS' or room['errors'] or room['samples']!=494*8+1
            or room['mesh_vertices']!=111079 or limits['thumb_intersections'][1][0]
            or any(not (0.<=limits[k][0][0]<=limits[k][1][0]<=bound)
                   for k,bound in [('Index',.5),('Thumb',.5),('Mid',.5),('chin',1.),('press',1.)])
            or limits['lateral'][1][0]>.3 or abs(limits['line'][1][0]-158.2)>.5
            or any(limits[k][0][0]<0. for k in ('L_hand','R_hand','L_arm','R_arm','tip'))
            or water['verdict']!='PASS' or water['errors'] or joints['verdict']!='PASS'
            or joints['errors'] or not (0.<=joints['projection_px']<=1.)
            or joints['assembly']['maximum_gap_mm']>1):
        raise ValueError('海の位相、机の接触または発射場での結合を再検査')
    trajectory=[r['inclination_deg'] for r in rows if 520<=r['frame']<=585]
    if (len(trajectory)!=66 or abs(trajectory[0])>.005 or abs(trajectory[-1]-90.)>.005
            or any(b<a-.005 for a,b in zip(trajectory,trajectory[1:]))
            or rows[-1]['frame']!=690 or rows[-1]['maximum_gap_mm']>1.):
        raise ValueError('直立角度または段間検証の欠測')


def launch_checks(entry,clearance,rig):
    """係留、クランプの開閉、噴流源、燃焼室の同時検証を本番の必須条件にする。"""
    if (any(x['verdict']!='PASS' or x['errors'] for x in (entry,clearance,rig))
            or entry['moored']['tested']!=38 or not 0.<=entry['moored']['peak']<=1.
            or not 0.<=entry['error_mm']<=.1 or clearance['samples']!=1444
            or not clearance['tests'] or not min(x[0] for x in clearance['tests'])>=.5
            or rig['samples']!=1441 or not 0.<=rig['gap_mm'][0]<=.1
            or not rig['beacon_margin_px'][0]>=7. or len(rig['release'])!=4
            or not all(t is not None and 247.75<=t<=248.75 for t in rig['release'])
            or not rig['camera_to_jaw'][0]>=.5 or len(rig['opening_m'])!=5):
        raise ValueError('発射台の接続または離隔')
    rows=rig['track']
    if [x['frame'] for x in rows]!=[i/4 for i in range(1441) if i%4==0 or 900<=i<=1024]:
        raise ValueError('離床時の時刻が欠落')
    prior=[0.]*4
    for row in rows:
        n=row['frame']
        if (len(row['jaw'])!=4 or not 0.<=row['offset_mm']<=.1
                or not 0.<=row['engine_mm']<=1. or not row['altitude']>=-.0001):
            raise ValueError(('開口部の位置',n))
        angles=[x[2] for x in row['jaw']]
        if (any(not -.29<=b-a<=.00001 for a,b in zip(prior,angles))
                or any(not -2.5501<=x<=.00001 for x in angles)
                or n>=261 and any(abs(x+2.55)>.0001 for x in angles)
                or n<=241 and any(abs(x)>.0001 for x in angles)):
            raise ValueError(('拘束の解除',n))
        prior=angles


def prove(folder,mode):
    from pickup import logs
    config=read(folder/'settings.json')
    scene=config['source_scene']
    camera=read(folder/'camera.json')['rows']
    entry=read(folder/'camera_entry.json')
    if entry['verdict']!='PASS' or entry['errors']:
        raise ValueError('カメラの境界で変化')
    if (len(camera)<1 or any(x['frame']!=i+1 or x['fps']!=30 or x['shutter_frames']!=.5
               or x['view_transform']!='AgX' for i,x in enumerate(camera))):
        raise ValueError('カメラ時刻の欠落')
    if scene==3:
        overlap=read(folder/'overlap.json')
        if (overlap['verdict']!='PASS' or overlap['errors'] or overlap['markers']!=85
                or overlap['clocks']!=30 or overlap['plumes']!=12):
            raise ValueError('延長した追走の検査に欠測')
        if 'spacing.py' in config['scripts']:
            chase=read(folder/'end_state.json')['overlap']
            pad=chase['pad_summary']
            test=chase['surface_summary']
            if (pad['slide_mm_frame_leg'][0]>=.044 or pad['errors']
                    or test['hits'] or any(test['left_wrist']['intersections'].values())
                    or chase['tail_clearance']['closest']['gap_px']<3):
                raise ValueError('足底、手、尾と槍の離隔に違反')
        if mode=='keys':
            match=read(folder/'duplicate.json')
            ridge=match['ridge']
            if (match['guard_sha']!=digest(folder/'0000.png') or match['first_sha']!=digest(folder/'0001.png')
                    or ridge['over_30']>125 or abs(ridge['max_patch'][0])>6.):
                raise ValueError('同時刻の白い稜線、または照合用の原画の変更')
    if scene==4:
        room=read(folder/'tools.json')['contacts']
        water=read(folder/'water_entry.json')
        joints=read(folder/'joints.json')
        workshop_checks(room,water,joints)
        if 'detail04.py' in config['scripts']:
            measure('workshop_motion.py',folder)
        if mode=='keys':
            ref=read(folder/'duplicate.json')
            if (ref['guard_sha']!=digest(folder/'0000.png') or ref['first_sha']!=digest(folder/'0001.png')
                    or abs(ref['surface']['max_patch'][0])>6. or abs(ref['surface']['mean'])>.5):
                raise ValueError('海の月光の段差')
    if scene==5:
        launch_checks(*(read(folder/(name+'.json')) for name in ('cape_entry','clearance','mounted')))
        measure('launch_motion.py',folder)
        if mode=='keys':
            ref=read(folder/'duplicate.json')
            fog=read(folder/'background.json')
            retry=read(folder/'restart.json')
            if (retry['verdict']!='PASS' or retry['source']!=folder.name
                    or retry['check']!=[244,220,90] or retry['reverse']==folder.name
                    or [q['frame'] for q in retry['pairs']]!=[90,220,244]
                    or any(not (abs(q['mean'])<.5 and q['maximum_80']<4. and abs(q['panel'])<6.)
                           or q['sha256']!=[digest(loc/('%04d.png'%q['frame'])) for loc in
                                            (folder,folder.parent/retry['reverse'])]
                           for q in retry['pairs'])):
                raise ValueError('照明の撮影順依存または再開テストの欠落')
            if (fog['verdict']!='PASS' or [q['frame'] for q in fog['pairs']]!=[358,360]
                    or any(not q['mad']<1. or not abs(q['max_patch'][0])<6.
                           or q['sha256']!=[digest(loc/('%04d.png'%q['frame'])) for loc in
                                            (folder,folder.parent/fog['control'])]
                           for q in fog['pairs'])):
                raise ValueError('背景を残した撮影との比較')
            if (ref['guard_sha']!=digest(folder/'0000.png') or ref['first_sha']!=digest(folder/'0001.png')
                    or not ref['overlap']['mad']<1. or not abs(ref['overlap']['max_patch'][0])<=6.):
                raise ValueError('朝の発射台の同時刻検査')
    images=sorted(folder.glob('[0-9][0-9][0-9][0-9].png'))
    if not images:
        raise ValueError('審査原画なし')
    for p in images:
        expected=read(p.with_suffix('.json'))
        if expected['frame']!=int(p.stem) or digest(p)!=expected['sha256']:
            raise ValueError('審査後に原画が変化 '+p.name)
    logs(folder,images)
    if mode=='preview':
        report=read(folder/'motion_metrics.json')
        targets=list(range(1,len(camera)+1,2))
        if (report['fps']!=15 or not report['pts_contiguous'] or report['size']!=[854,480]
                or report['frames']!=len(targets) or report['unique']!=len(targets)
                or [x['source'] for x in report['luma']]!=targets
                or [int(p.stem) for p in images]!=targets
                or report['mp4']!=folder.name+'.mp4'
                or report['sha256']!=digest(folder.with_suffix('.mp4'))):
            raise ValueError('試写のフレームと復号記録が不一致 '+folder.name)
