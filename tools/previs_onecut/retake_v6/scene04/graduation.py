"""A/Bの二桁、C/Dの一桁を対数距離で刻む。印刷物は象牙色の上面だけに貼る。"""
from pathlib import Path
from math import log10
from PIL import Image,ImageDraw,ImageFont
import json
ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene04'
SCALE=24
FONT='/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf'
def scale_map(part,length_mm,width_mm,scales):
    w=round(length_mm*SCALE)
    h=round(width_mm*SCALE)
    im=Image.new('L',(w,h),0)
    d=ImageDraw.Draw(im)
    rows=[]
    for tag,top,repeat in scales:
        x0=(length_mm-250)*.5*SCALE
        unit=250*SCALE/repeat
        def row(x,base,cap):
            y0=round(base*SCALE)
            y1=round(cap*SCALE)
            return [(x,y0),(x,y1)] if top else[(x,h-y0),(x,h-y1)]
        def text(x,y,k,size):
            font=ImageFont.truetype(FONT,round(size*SCALE))
            d.text(row(x,y,y)[0],str(k),font=font,anchor='mm',fill=254)
        text(x0*.42,3.92,tag,4.4)
        for j in range(repeat):
            for i in range(100,1001):
                if i==1000 and j<repeat-1:continue
                sub=(2 if i<200 else 5 if i<400 else 10)*repeat
                major=i%100==0
                if not major and i%sub:continue
                x=x0+(j+log10(i/100))*unit
                medium=(i%(5*sub)==0)
                size=3.68 if major else 2.84 if medium else 1.73
                width=.49 if major else .31 if medium else .172
                d.line(row(x,.32,size),fill=255,width=round(width*SCALE))
                if major:text(x,5.64,i//100 if i<1000 else 1,3.48)
                rows.append([tag,j,i/100,x/SCALE,size,width])
        if tag in ('A','D'):
            for x in (.91*length_mm,.082*length_mm):
                text(x*SCALE,9.93,'1:1' if tag=='D' else 'x²',1.75)
    im.save(ROOT/f'rule_{part}.png')
    return rows

if __name__=='__main__':
    items=[]
    items.extend(scale_map('fixedA',280.,12.25,[('A',False,2)]))
    items.extend(scale_map('fixedD',280.,12.25,[('D',True,1)]))
    items.extend(scale_map('moving',290.,15.84,[('B',True,2),('C',False,1)]))
    (ROOT/'graduations.json').write_text(json.dumps(items))
    print(len(items))
