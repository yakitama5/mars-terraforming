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


def lunar_checks(q):
    """前後逆、靴の先行、接触フレームの移動、手の交差、砂の滞留を拒否する。"""
    rays=q['rays']
    dust=q['dust']
    if (q['verdict']!='PASS' or q['errors'] or q['intersections'] or q['flag_vertices']!=19931
            or q['glove_vertices']<1000 or q['shin_vertices']<6000 or not q['pad_mm']<.08
            or len(q['sole'])!=2 or any(x['contact']<=0 for x in q['sole'])
            or len(q['feet'])!=4 or any(x[2]<230 or x[3]<-55. or len(x)!=5 or x[4]<12 for x in q['feet'])
            or rays['azimuths']<96 or rays['clear_rays']<288 or not rays['seating_min_mm']>.35
            or not rays['forward_x'][0]>.13 or not rays['back_x'][1]<-.085):
        raise ValueError('月面の接地、ヘルメットの向きまたは装着')
    times=sorted(set(range(0,241))|{i/4 for i in range(338,543)}|{i/8 for i in range(784,956)})
    if q['samples']!=len(times) or [p['frame'] for p in q['track']]!=times:
        raise ValueError('月面の時刻に欠測')
    if not 124.<=q['first_boot']<165.:
        raise ValueError('靴の初出')
    visible=next((r['frame'] for r in q['track'] if r['leg_margin_px']<=0.),None)
    if visible!=q['first_boot']:
        raise ValueError('靴の初出が実測と一致しない')
    for moment in ('104','105','106','114','123'):
        points=[item['xy'] for item in q['shadow'][moment]]
        x,y=zip(*points)
        if (len(points)!=4 or not all(.02<=v<=.989 for v in (*x,*y))
                or not max(x)-min(x)>=.199 or not y[1]-y[0]>=.05 or not y[2]-y[3]>=.036):
            raise ValueError('旗の影が欠けるか小さすぎる '+moment)
    for p in q['track']:
        n=p['frame']
        z=p['shaft_z']
        if (not -.221<z<.181 or n<105 and not z>.00005 or n>105 and not z<-.00005
                or 115<=n<124 and abs(z+.22)>.00326 or n>=124 and abs(z+.22)>.00005
                or n<124. and not p['leg_margin_px']>3.
                or n==105 and (abs(z)>.00005 or not .25<p['flag'][0]<.66 or not .38<p['flag'][1]<.86)
                or not .68<p['torso']<=1.00001 or not .0<=p['wrist_mm']<.2
                or not 0.<=p['edge_mm']<1.2 or len(p['grip_mm'])!=6
                or any(not 0.<=d<=1.9 for d in p['grip_mm'])):
            raise ValueError(('手、旗または靴の位置',n))
    if (dust['total']!=132873 or dust['gravity_m_s2']!=1.62 or not dust['gravity_error']<.000001
            or not 105.<=dust['birth'][0]<105.1 or not dust['last_impact']<180.
            or any(not 0.<=dust[k]<.001 for k in ('first_mm','second_mm','rest_mm'))):
        raise ValueError('砂の軌道または重力')


def uncull(folder,required):
    """別プロセス、撮影順の違う全表示版、対応する原画そのものを照合し直す。"""
    from run import BLENDER,HERE,OUT
    report=read(folder/'original.json')
    other=report['control']
    if (not other.isidentifier() or report['kind']!='original' or report['verdict']!='PASS'
            or report['source']!=folder.name or folder.parent.resolve()!=OUT.resolve()
            or not required.issubset({r['frame'] for r in report['pairs']})):
        raise ValueError('全表示で撮影した原画が不足')
    python=Path(BLENDER).parents[1]/'Resources/5.3/python/bin/python3.13'
    subprocess.run([python,HERE/'crosscheck.py',folder.name,other],
                   check=True,stdout=subprocess.DEVNULL)
    if report!=read(folder/'original.json'):
        raise ValueError('画角外の再検証が事前記録と不一致')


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
    if scene==6:
        lunar_checks(read(folder/'touch.json'))
        measure('lunar_motion.py',folder)
        measure('lunar_turn.py',folder)
        if mode=='keys':
            uncull(folder,{34,69,105,110,128,164,240})
            ref=read(folder/'duplicate.json')
            if (ref['guard_sha']!=digest(folder/'0000.png') or ref['first_sha']!=digest(folder/'0001.png')
                    or not ref['overlap']['mad']<1. or not abs(ref['overlap']['max_patch'][0])<=6.):
                raise ValueError('煙と逆光の同時刻検査')
    if scene==7:
        measure('orbital_motion.py',folder)
        if mode=='keys':
            uncull(folder,{1,65,84,133,148,161,175,176,180,193,194,206,234,238,239,242,243,292,294,359,420})
            proof=read(folder/'contributions.json')
            measure('optical_diff.py',folder)
            if (proof!=read(folder/'contributions.json') or proof['verdict']!='PASS' or
                    proof['errors'] or not {'panel','smooth','bare','opaque','lining','dark','cold','blank'}
                        ==set(proof['measurements'])):
                raise ValueError('光学対照の再検証が事前記録と不一致')
            ref=read(folder/'duplicate.json')
            if (ref['guard_sha']!=digest(folder/'0000.png') or ref['first_sha']!=digest(folder/'0001.png')
                    or not ref['overlap']['mad']<1. or not abs(ref['overlap']['max_patch'][0])<=6.):
                raise ValueError('月面とヘルメットの同時刻検査')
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
