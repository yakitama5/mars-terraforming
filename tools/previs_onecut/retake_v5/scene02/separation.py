"""同じ時刻の旧ゲート、再撮、本番原寸拡大と評価頂点の照合。"""
from pathlib import Path
import json
import sys
from PIL import Image,ImageDraw
from boards import read,mark,V5
from evidence import digest


def report(take,probe):
    folder=V5/take
    qa=folder/'qa'
    qa.mkdir(exist_ok=True)
    measure=V5/probe
    assert digest(folder/'trajectory.json')==digest(measure/'trajectory.json')
    assert digest(folder/'foot.json')==digest(measure/'foot.json')
    m=read(measure/'macro.json')
    t=read(measure/'tracking.json')
    report={}
    for label,data,lo,hi,key in [('tree',m,420,475,'separation_px'),
                                 ('prey',t,598,649,'clearance_px'),
                                 ('heads',t,598,649,'heads_px')]:
        check=[r for r in data if lo<=r['frame']<=hi]
        worst=min(check,key=lambda r:r[key])
        report[label]=dict(count=len(check),min_px=worst[key],frame=worst['frame'])
    print(report)
    records=dict(summary=report,macro=m,tps=t,
                 probe_script=digest(Path(__file__).with_name('geometry04.py')),
                 source=digest(folder/'trajectory.json'))
    (qa/'separation.json').write_text(json.dumps(records,indent=2))
    for frames,name in [([432,451,468],'ear'),([598,630,649],'aim')]:
        s=Image.new('RGB',(1280,1080))
        for i,n in enumerate(frames):
            for j,edition in enumerate(('gate03',take)):
                im=Image.open(V5/edition/f'frames/{n:04}.png')
                tile=mark(im.resize((640,360),Image.Resampling.LANCZOS),f'{edition} F{n}')
                s.paste(tile,(640*j,360*i))
        s.save(qa/f'delta_{name}.png')
    tip=Image.new('RGB',(1200,450))
    for i,n in enumerate((432,451,468)):
        x=int(next(r for r in m if r['frame']==n)['center_x_px'])
        crop=Image.open(folder/f'frames/{n:04}.png').crop((x-200,125,x+200,575))
        tip.paste(mark(crop,f'F{n}   1:1'),(400*i,0))
    tip.save(qa/'grain_1x.png')


if __name__=='__main__':report(*sys.argv[1:])
