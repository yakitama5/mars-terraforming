"""Blenderで測った足底と関節の値を同じ時刻の検査原画と対応させる。"""
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
from run import HERE,OUT
from pickup import logs


def project(d):
    m=np.linalg.inv(np.array(d['camera_world']))
    local=np.array(d['joints'])@m[:3,:3].T+m[:3,3]
    return (.5+local[:,:2]*[-1.,-16/9]/local[:,2:]*d['lens']/d['sensor_width']).tolist()


def write(folder):
    stats=json.loads((folder/'column_check.json').read_text())
    if stats['verdict']!='PASS':
        raise RuntimeError(stats['errors'][:3])
    track={r['frame']:r['legs'] for r in json.loads((folder/'limbs.json').read_text())}
    logs(folder,[folder/f'{i:04d}.png' for i in range(101,133)])
    for aspect in range(2):
        for trace in (False,True):
            cells=[]
            for k,side in enumerate(('左後','左前','右後','右前')):
                for j,label in enumerate(('最大屈曲','着地 1f 前','着地','着地 1f 後')):
                    i=101+8*k+4*aspect+j
                    d=json.loads((folder/f'{i:04d}.json').read_text())
                    f=d['source_frame']
                    measure=track[f][k]
                    bend='肘' if k%2 else '膝'
                    a,b,h=[measure[key] for key in ('bend_deg','ankle_deg','ground_m')]
                    info=f'{bend} {a:04.1f}°     足首 {b:04.1f}°     足底 {h*100:+.1f} cm'
                    entry=dict(image=f'{i:04d}.png',heading=f'{side}    {label}    F{f:g}',value=info)
                    if trace:
                        entry['lines']=project(d)
                    cells.append(entry)
            name=('oblique' if aspect else 'lateral')+('_axis' if trace else '')
            data=dict(title='Dear Mars     /     Scene 2     /     マンモスの柱状脚     '+('斜め' if aspect else '側面'),
                note='Cycles Metal     720p     /     検査用の露光停止・補助光あり     /     足底は土壌面からの最小距離     /     屈曲は劇中登場域の整数フレーム最大',
                columns=4,width=480,output=name+'.png',cells=cells)
            path=folder/(name+'.json')
            path.write_text(json.dumps(data,ensure_ascii=False,indent=2))
            subprocess.run(['swift','-module-cache-path',str(OUT/'SwiftModules'),HERE/'annotate.swift',path],check=True)


if __name__=='__main__':
    write(OUT/sys.argv[1])
