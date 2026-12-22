"""静止画と注記の対応を検査し、レビュー用の原画一覧を作成する。"""
import json
import subprocess
import sys
from encode import digest
from run import OUT,HERE
from pickup import logs


def write(folder,stem,title,note,cells,width=480,columns=4):
    files=[folder/f'{f:04d}.png' for f,_,_ in cells]
    logs(folder,files)
    entries=[]
    for (f,heading,value),image in zip(cells,files):
        stamp=json.loads(image.with_suffix('.json').read_text())
        if f!=stamp['frame'] or stamp['sha256']!=digest(image):
            raise ValueError(image)
        entries.append(dict(image=image.name,heading=heading,value=value))
    d=dict(columns=columns,width=width,cells=entries,title=title,note=note,output=stem+'.png')
    path=folder/(stem+'.json')
    path.write_text(json.dumps(d,ensure_ascii=False,indent=2))
    subprocess.run(['swift','-module-cache-path',str(OUT/'SwiftModules'),HERE/'annotate.swift',path],check=True)


def hands(folder):
    items=[]
    for i,part in enumerate(('先頭    右手・後端寄り','先頭    左手・中央','投擲    右手・重心付近','追い上げ    左手・中央')):
        for j,view in enumerate(('横から','反対側から','槍軸方向から')):
            items.append((3*i+j+1,part,view))
    write(folder,'grips','Dear Mars     /     Scene 2     /     狩人の手と槍',
          'Cycles Metal     720p     /     F692     /     検査用に背景を外し、補助光を追加。シャッター停止。',items,544,3)
    if (folder/'0013.png').exists():
        items=[(i,'追い上げ    左手首',text) for i,text in zip((13,14,15,10,11,12),
            ('肘と手の甲','上半身と肘','下から','握りの外側','反対側','槍軸方向から'))]
        write(folder,'wrist','Dear Mars     /     Scene 2     /     最後尾の左手首',
              'F0692     /     上段は身体を含む原形、下段は前腕と手。指の接触と前腕からのつながりを確認。',items,610,3)


def scene(folder,number,indices):
    samples=json.loads((folder/'camera.json').read_text())['rows']
    settings=json.loads((folder/'settings.json').read_text())
    frames={r['frame']:r for r in samples}
    cells=[]
    for f in indices:
        cam=frames[f]
        speed=f"{cam['lens_mm']:.1f} mm     F{cam['fstop']:.1f}     {cam['exposure_ev']:+.2f} EV"
        cells.append((f,f'F{f:04}     {(f-1)/30:.2f} 秒',speed))
    w,h=settings['size']
    write(folder,'stills','Dear Mars     /     Scene '+str(number)+'     /     主要ショット',
          f"Cycles Metal     {w} × {h}     /     AgX     /     30 fps 基準     /     シャッター {settings['shutter']}",cells)


if __name__=='__main__':
    name,kind=sys.argv[1:3]
    if kind=='hands':
        hands(OUT/name)
    else:
        scene(OUT/name,kind,map(int,sys.argv[3].split(',')))
