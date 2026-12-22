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
