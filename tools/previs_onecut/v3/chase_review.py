"""走行と把持の対応。元カメラから各人を切り出し、同一時刻の前傾・槍・肘を照合する。"""
import json
import subprocess
import sys
import numpy as np
from run import OUT,HERE
from performance import record
from encode import digest
from pickup import logs


def bounds(v):
    return list(map(float,(min(v),max(v))))


def project(cam,xyz):
    matrix=np.linalg.inv(cam['camera_world'])
    p=matrix[:3,:3]@xyz+matrix[:3,3]
    if p[2]>=0:
        raise ValueError('被写体の背面')
    scale=cam['lens_mm']/cam['sensor_mm']/-p[2]
    return np.array([.5,.5])+p[:2]*scale*np.array([1,16/9])


def body(cam,actor):
    p=cam['hunters'][actor]
    bones={name:np.array(xyz) for name,xyz in p['bones'].items()}
    forward=np.array(p['forward'])
    shoulder=(bones['L_Upperarm']+bones['R_Upperarm'])*.5
    center=np.array(p['grips'][0]['center'])
    if actor==0:
        center=np.array(p['grips'][1]['center'])
    rel=center-shoulder
    def flex(side):
        a,b,c=[bones[side+'_'+joint] for joint in ('Upperarm','Forearm','Hand')]
        return float(np.degrees(np.arctan2(np.linalg.norm(np.cross(b-a,c-b)),(b-a)@(c-b))))
    elbows={g['side']:flex(g['side']) for g in p['grips']}
    values=record(p,cam['camera_world'])
    screen=project(cam,bones['Pelvis']+.24*np.array([0,0,1]))
    coords=np.array([project(cam,v) for v in bones.values()])
    dy=max(abs(coords[:,1]-screen[1]))+.024
    dx=max(abs(coords[:,0]-screen[0]))+.015
    size=min(1.,max(.16,2.1*dy,2.1*dx))
    origin=np.clip(screen-size*.5,0.,1.-size)
    return dict(crop=[*map(float,origin),size,size],elbows=elbows,
                lean_deg=values['lean_deg'],carry_deg=values['carry_deg'],
                shin_deg=values['shin_deg'],rear=values['rear'],
                shoulder_dz_m=float(rel[2]),shoulder_forward_m=float(rel@forward))


def threat(folder,mode):
    rows={r['frame']:r['action'] for r in json.loads((folder/'limbs.json').read_text()) if 'action' in r}
    times=([659,665,669,673,677,681,685,689,693,697,701,705,709,713,717] if mode=='preview' else
           [658,665,672,674,677,680,682,684,686,689,692,695,699,703,707,718])
    if mode=='keys':
        times=sorted(int(p.stem) for p in folder.glob('0???.png') if int(p.stem)>=658)
    elif (folder/'0718.png').exists() and (folder/'0680.png').exists():
        times=[658,665,669,673,676,678,680,683,686,689,692,696,700,703,707,718]
    files=[folder/f'{f:04}.png' for f in times]
    logs(folder,files)
    cells=[]
    for f,p in zip(times,files,strict=True):
        if digest(p)!=json.loads(p.with_suffix('.json').read_text())['sha256']:
            raise ValueError(p)
        r=rows[f]
        head=r['rotations']['Head_0']
        skin=r['skin']
        # 左へ走り抜ける。鼻と尾が収まる範囲を選び、シルエットの比較を可能にする。
        uv=np.asarray([v['uv720'] for v in skin.values()])/[1280.,720.]
        uv[:,1]=1-uv[:,1]
        size=max(.49,min(1.,max(np.ptp(uv,axis=0))+.21))
        mid=(uv.max(0)+uv.min(0))*.5
        mid[1]-=.065
        origin=np.clip(mid-size*.5,0,1-size)
        label=f"頭のヨー {head['yaw']:+.1f}°     ピッチ {head['pitch']:+.1f}°     ロール {head['roll']:+.1f}°"
        cells.append(dict(image=p.name,heading=f'F{f:04}     {(f-1)/30:.2f} 秒',value=label,crop=[*origin,size,size]))
    page=dict(title='Dear Mars     /     Scene 2     /     マンモスの牽制と体重移動',
        note='劇中の原画を拡大。首の付け根の姿勢を進行方向から計測。走行の上下動と鼻の節間の遅れは同じテイクの acting.json に収録。',
        columns=3 if len(times)%3==0 else 4,width=412,output='resistance.png',cells=cells)
    path=folder/'resistance.json'
    path.write_text(json.dumps(page,ensure_ascii=False,indent=2))
    subprocess.run(['swift','-module-cache-path',str(OUT/'SwiftModules'),HERE/'annotate.swift',path],check=True)


def check(folder):
    settings=json.loads((folder/'settings.json').read_text())
    threat(folder,settings['mode'])
    preview=settings['mode']=='preview'
    camera=json.loads((folder/'camera.json').read_text())['rows']
    fractions=json.loads((folder/'subframes.json').read_text())
    rows=sorted([r for r in fractions+camera if 665<=r['frame']<=718],key=lambda r:r['frame'])
    if not np.all(np.diff([r['frame'] for r in rows])==.25):
        raise ValueError('走行時刻に欠測')
    track={r['frame']:[body(r,i) for i in range(3)] for r in rows}
    actors=[]
    for index in range(3):
        data=[persons[index] for persons in track.values()]
        metrics={name:bounds([item[name] for item in data])
            for name in ('shoulder_dz_m','shoulder_forward_m','lean_deg','carry_deg')}
        metrics['elbow_deg']={s:bounds([r['elbows'][s] for r in data])
            for s in data[0]['elbows']}
        actors.append(metrics)
    report=dict(actors=actors,samples=[dict(frame=f,poses=a) for f,a in track.items()])
    (folder/'chase.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    print('肘の屈曲°、両肩中点から握りまでの上下幅・前後幅cm')
    for metric in actors:
        print(metric['elbow_deg'],*(round(np.ptp(metric[k])*100,2)
            for k in ('shoulder_dz_m','shoulder_forward_m')))
    times=[665,669,673,677,681,685,689,693,697,701,705,709,713,717]
    if settings['mode']=='keys':
        times=[int(v.stem) for v in sorted(folder.glob('0???.png')) if 665<=int(v.stem)<=718]
        if len(times)<2:
            raise ValueError('全員の走行画像が不足')
    elif not preview or all((folder/f'{f:04d}.png').exists() for f in (678,680,692,700,704,718)):
        times=[665,669,673,676,678,680,683,686,689,692,696,700,703,704,707,711,715,718]
    files=[folder/f'{f:04}.png' for f in times]
    logs(folder,files)
    for file in files:
        if digest(file)!=json.loads(file.with_suffix('.json').read_text())['sha256']:
            raise ValueError(file)
    for part,block in enumerate(np.array_split(times,2),1):
        cells=[]
        for f in block:
            for i,v in enumerate(track[f]):
                title=('両手持ち','投擲準備','腰横で保持')[i]
                leg='左' if v['rear']=='L' else '右'
                label=f"前傾 {v['lean_deg']:.0f}°    槍の仰角 {v['carry_deg']:.0f}°    後脚（{leg}）の脛 {v['shin_deg']:.0f}°"
                cells.append(dict(image=f'{f:04}.png',heading=f'F{f}    {title}',value=label,crop=v['crop']))
        name=f'runners_{part}'
        width,height=settings['size']
        page=dict(title=f'Dear Mars     /     Scene 2     /     三人の追走     {part} / 2',
              note=f'{width} × {height} の原画から各人を拡大。実際の配置と間隔は全景を参照。前傾と脛は進行方向に対する鉛直基準。槍の角度はワールド水平面基準。',
              columns=3,width=448,output=name+'.png',cells=cells)
        path=folder/(name+'.json')
        path.write_text(json.dumps(page,ensure_ascii=False,indent=2))
        subprocess.run(['swift','-module-cache-path',str(OUT/'SwiftModules'),HERE/'annotate.swift',path],check=True)


if __name__=='__main__':
    check(OUT/sys.argv[1])
