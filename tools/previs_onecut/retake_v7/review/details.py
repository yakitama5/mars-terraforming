"""独立審査で縮小・間引きのため読めなかった点の追補。"""
import argparse
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw

from boards import edit, clk, FILM, OLD_SHA, OUT, tl, watch
from media import START
from cadence import STEPS
from summary_sheet import face

INK='#e8e9eb'
BLUE='#8dc8ee'
GOLD='#eeb68a'
SIZE=1360


class Board:
    def __init__(self,title,caption,rows,stride,extra=0):
        self.canvas=Image.new('RGB',(SIZE,96+rows*stride+extra),'#101319')
        self.draw=ImageDraw.Draw(self.canvas)
        self.label(21,30,title,25)
        self.label(22,66,caption,17,GOLD)
        self.stride=stride

    def label(self,x,y,value,size=16,color=INK):
        font=face(5,size)
        assert self.draw.textlength(value,font=font)+x<=SIZE-6
        self.draw.text((x,y),value,font=font,fill=color,anchor='lm')

    def panel(self,image,x,y,label,width=None):
        if width:
            image=image.resize((width,round(width*9/16)),Image.Resampling.LANCZOS)
        self.canvas.paste(image,(x,y))
        self.label(x,y+image.height+16,label)

    def save(self,path):
        self.canvas.save(path,compress_level=4)
        return tl.sha(path)


def grain(frame):
    page=Board('7章を通して見る光と粒','左2列は全景　　右2列は同一座標の原寸　　いずれも上映ファイルを復号した画像',7,216)
    rows=[(118,688,359),(681,595,370),(1151,311,103),(1471,874,237),
          (1934,147,108),(2640,958,117),(2950,256,264)]
    for i,(g,x,y) in enumerate(rows):
        for side,(tag,number) in enumerate((('V6',clk.v6(g)),('V7',g))):
            image=frame(side,number)
            top=91+page.stride*i
            page.panel(image,20+344*side,top,f'{tag}    G{number:04}',width=328)
            patch=image.crop((x,y,x+300,y+184))
            page.panel(patch,714+319*side,top,f'{tag}     1 : 1')
    return page


def cuts(frame):
    page=Board('動きと光の変わり目','各段は左から時間順。2段目以降は毎コマ、6段目は原寸。最下段は5段目の続きで、旗と空が入るところ。',10,182,extra=72)
    bands=((484,495,501,509,524), *[range(center-2,center+3) for center in
                                  (896,912,920,2430,2439,2459,2623,2641)],range(2431,2436))
    for i,gs in enumerate(bands):
        for j,g in enumerate(gs):
            image=frame(1,g)
            if i==5:
                image=image.crop((776,34,1032,250))
            page.panel(image,20+266*j,91+i*page.stride+(72 if i>5 else 0),f'G{g:04}',width=None if i==5 else 256)
    return page


def waveform(page,samples,x0,y0,radius):
    values=samples.reshape(1200,-1)
    for i,(lo,hi) in enumerate(zip(values.min(1),values.max(1))):
        page.draw.line((x0+i,y0-hi*radius,x0+i,y0-lo*radius),fill=BLUE)


def impacts(frame,src):
    events=tl.read(OUT/'sound/placements.json')
    motion=tl.read(OUT/'basin/Tension02/footfall.json')
    assert [360+f for f in motion['events']]==list(STEPS)
    assert motion['fields'][:2]==['F','offset_y_720']
    first,last=STEPS[0]-3,STEPS[-1]+9
    cut=f'atrim=start_sample={clk.sample(first)}:end_sample={clk.sample(last)}'
    audio=subprocess.check_output([*START,'-i',str(src),'-map','0:a:0','-af',cut,
                                   '-f','f32le','-ac','2','-ar','48000','-'])
    stereo=np.frombuffer(audio,dtype='<f4').reshape(-1,2)
    assert len(stereo)==(last-first)*1600
    page=Board('草原の6歩　　地面から届く衝撃',
        '映像は各衝撃の前後。青は上映AACの左右、橙はカメラの縦揺れ。白線が効果音の開始、縦の目盛は1コマ。',6,308)
    scale=18/np.max(np.abs(stereo))
    measurements=[]
    for i,g in enumerate(STEPS):
        starts=[r['start_sample'] for r in events if r['event']['frame']==g and
                r['event']['label'] in ('地面を伝う衝撃','土の踏圧','潰れる草')]
        assert starts==[clk.sample(g)]*3
        offsets=[(row[0]+360-g,row[1]) for row in motion['rows'] if g-3<=row[0]+360<g+9]
        assert all(abs(y)<1e-6 for x,y in offsets if x<=0)
        onset=next(x for x,y in offsets if abs(y)>1e-6)
        peak=max(offsets,key=lambda p:abs(p[1]))
        assert onset==.125
        origin=(g-first-3)*1600
        part=stereo[origin:origin+19200]
        top=91+i*page.stride
        for j,num in enumerate([g-1,g,g+1,g+3,g+6]):
            page.panel(frame(1,num),20+266*j,top,f'G{num:04}',width=256)
        for j in range(13):
            x=112+j*100
            page.draw.line((x,top+181,x,top+296),fill='#293540')
        page.label(20,top+200,'音　左',16,BLUE)
        page.label(20,top+237,'音　右',16,BLUE)
        page.label(20,top+278,'上下動',16,GOLD)
        for ch in range(2):
            waveform(page,part[:,ch],112,top+200+37*ch,scale)
        page.draw.line([(412+x*100,top+276-y*1.38) for x,y in offsets],fill=GOLD,width=2)
        page.draw.line((412,top+181,412,top+296),fill=INK,width=2)
        measurements.append(dict(G=g,source_sample=starts[0],pitch_onset_frames=onset,peak_frames=peak[0],
                            signed_peak_px=round(peak[1],4),rms_before=float(np.sqrt(np.mean(part[:4800]**2))),
                            rms_first100ms=float(np.sqrt(np.mean(part[4800:9600]**2)))))
    return page,measurements


def run(take):
    assert take.isidentifier()
    target=OUT/'review'/take
    root=OUT/'prints'/take
    contact=tl.read(target/'contact.json')
    assert contact['film']==tl.sha(root/FILM) and contact['baseline']==OLD_SHA
    dest=target/'additional'
    dest.mkdir(exist_ok=True)
    inputs=(edit.PREVIOUS,root)
    entries=(edit.ORIGIN,tl.read(root/'frames.json'))
    seen=({},{})

    def frame(side,g):
        raw=cv2.imread(str(inputs[side]/f'decoded/{g:04}.png'),cv2.IMREAD_COLOR)
        key=watch.digest(raw)
        assert entries[side][g-1]['G']==g and key==entries[side][g-1]['rgb']
        seen[side][str(g)]=key
        return Image.fromarray(cv2.cvtColor(raw,cv2.COLOR_BGR2RGB))

    pages={'Grain':grain(frame).save(dest/'Grain.png'),'Cuts':cuts(frame).save(dest/'Cuts.png')}
    board,steps=impacts(frame,root/FILM)
    pages['Steps']=board.save(dest/'Steps.png')
    note=dict(film=contact['film'],baseline=OLD_SHA,pages=pages,impulses=steps)
    tl.dump(dest/'details.json',dict(note,frames=dict(v6=seen[0],v7=seen[1])))
    tl.dump(dest/'steps.json',note)
    print('追加照合',len(seen[0]),len(seen[1]),len(pages),len(steps),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('take')
    run(parser.parse_args().take)
