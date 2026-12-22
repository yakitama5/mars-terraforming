"""同時刻の旧版と再撮影を等倍率で並べ、角度と投影軌跡を照合する。"""
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from run import OUT,HERE
from pickup import logs
from encode import digest
from chase_review import body
from acting_report import actor_sample


def page(folder,name,title,note,cells,w=448,cols=3):
    path=folder/(name+'.json')
    path.write_text(json.dumps(dict(title='Dear Mars     /     Scene 2     /     '+title,
        note=note,columns=cols,width=w,cells=cells,output=name+'.png'),ensure_ascii=False))
    subprocess.run(['swift','-module-cache-path',str(OUT/'SwiftModules'),HERE/'annotate.swift',path],check=True)


def frames(root,times):
    rows=json.loads((root/'camera.json').read_text())['rows']
    images=[root/f'{f:04}.png' for f in times]
    logs(root,images)
    for p in images:
        if json.loads(p.with_suffix('.json').read_text())['sha256']!=digest(p):
            raise RuntimeError(p)
    return [rows[f-1] for f in times]


def compare(folder,old):
    times=(703,707,718)
    samples=[frames(group,times) for group in (old,folder)]
    actors=[]
    for j,name in enumerate(('先頭・両手','投擲準備','腰横・追い上げ')):
        data=[[body(r,j) for r in batch] for batch in samples]
        size=max(q['crop'][2] for batch in data for q in batch)
        for i,group in enumerate((old,folder)):
            for k,f in enumerate(times):
                info=data[i][k]
                sample=actor_sample(samples[i][k],j)
                rect=np.asarray(info['crop'])
                origin=np.clip(rect[:2]+.5*(rect[2]-size),0.,1.-size)
                tag=('修正前','修正後')[i]
                actors.append(dict(image=f'../{group.name}/{f:04}.png',heading=f'{name}     {tag}     F{f:04}',
                     value=(f"槍 {sample['angle_deg']:+.1f}°     前傾 {sample['lean_deg']:.1f}°     "
                            f"腰の高さ {sample['hip_cm']:.1f} cm"),crop=[*map(float,origin),size,size]))
    page(folder,'retake','三人の追走     /     修正前と修正後',
        '各人の上段が修正前、下段が修正後。倍率は各人ごとに統一。仰角はワールド水平面、腰の高さは真下の地面が基準。',actors)
    times=(658,665,692,703,707,718)
    animals=[]
    for group in (old,folder):
        frames(group,times)
    for f in times:
        for i,group in enumerate((old,folder)):
            animals.append(dict(image=f'../{group.name}/{f:04}.png',
                heading=f"F{f:04}    "+('修正前','修正後')[i],value=f'{(f-1)/30:05.2f} 秒'))
    page(folder,'side_by_side','追走の全景',
        '左は修正前、右は修正後。どちらも同じ原画時刻。鼻と牙、尾、肩の高さ、3人の姿勢と槍を比較。',animals,664,2)


if __name__=='__main__':
    compare(OUT/sys.argv[1],OUT/'s02k08b')
