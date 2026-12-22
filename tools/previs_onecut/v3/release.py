"""審査後の撮影条件、接続検査、原画、映像が同一版か検証する。"""
import hashlib
import json
from pathlib import Path


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as src:
        for block in iter(lambda:src.read(2048*1024),b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text())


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
