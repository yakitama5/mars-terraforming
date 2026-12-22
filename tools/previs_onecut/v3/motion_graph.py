"""F0640〜0718の各1/4フレームの計測を比較する。画像は診断用でムービーには使用しない。"""
import json
import subprocess
import sys

import numpy as np
from run import OUT,HERE


def graph(folder):
    read=lambda key:json.loads((folder/(key+'.json')).read_text())
    acting=read('acting')
    if acting['verdict']!='PASS':
        raise ValueError('先に演技の測定結果を確認')
    def take(rows):
        result=[r for r in rows if 640<=r['frame']<=718]
        if [r['frame'] for r in result]!=np.arange(640,718.01,.25).tolist():
            raise ValueError('時刻の対応が取れない')
        return result
    limbs=take(read('limbs'))
    def rot(name,axis):
        return np.unwrap([r['action']['rotations'][name][axis] for r in limbs],period=360)
    def skin(name):
        return np.array([r['action']['skin'][name]['xyz'] for r in limbs])
    def curve(title,v,relative=False):
        values=v-(np.mean(v) if relative else 0)
        return dict(title=title,samples=np.round(values,5).tolist())
    def chart(title,lines,events,lo,hi,units='°'):
        for line in lines:
            if min(line['samples'])<lo or max(line['samples'])>hi:
                raise ValueError([title,line['title'],min(line['samples']),max(line['samples'])])
        return dict(title=title,lines=lines,events=events,lo=lo,hi=hi,units=units)
    mammoth=acting['mammoth']
    foot=[r['frame'] for r in mammoth['nods']]
    trunk=[curve(n,rot(r['name'],'local_pitch')) for n,r in zip(
        ['根元','第2節','第3節','先端'],mammoth['trunk_curve'],strict=True)]
    back=skin('withers')-skin('sacrum')
    pitch=np.degrees(np.arctan2(back[:,2],np.linalg.norm(back[:,:2],axis=1)))
    rows=[dict(name='マンモス',note='前脚の着地',plots=[
        chart('頭蓋の向き',[curve('ヨー',rot('Head_0','yaw')),curve('ピッチ',rot('Head_0','pitch'))],foot,-25,25),
        chart('鼻の曲げ角',trunk,foot,-25,50),
        chart('背中と骨盤',[curve('背中の傾斜',pitch),curve('骨盤ロール',rot('Spine_0','roll'))],foot,-20,40)])]
    for i,series in enumerate(read('acting_samples')):
        data=take(series)
        positions=[s['first'] for s in acting['hunters'][i]['steps']]
        def v(name):
            return np.array([r[name] for r in data])
        rows.append(dict(name=['先頭','2人目','3人目'][i],note=['両手持ち','投擲準備','腰横で保持'][i],plots=[
            chart('槍の仰角',[curve('水平基準',v('angle_deg'))],positions,-15,35),
            chart('胸と腰の捻り',[curve('両肩',v('shoulders_deg'),True),curve('骨盤',v('pelvis_deg'),True)],positions,-20,20),
            chart('上下動',[curve('頭',v('head_cm'),True),curve('腰',v('hip_cm'),True)],positions,-7,7,'cm')]))
    p=folder/'motion_graph.json'
    p.write_text(json.dumps(dict(rows=rows),ensure_ascii=False,allow_nan=False))
    subprocess.run(['swift','-module-cache-path',str(OUT/'SwiftModules'),HERE/'motion_graph.swift',p],check=True)


if __name__=='__main__':
    graph(OUT/sys.argv[1])
