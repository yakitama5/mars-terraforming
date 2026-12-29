"""旧尺と同じ両端の余白と刻みを保つ。黒入れと刻印は同じ版。"""
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw,ImageChops
def build():
    w,h=9112,1018
    paper=Image.new('L',(w,h))
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf',142)
    for metric in (True,False):
        side=Image.new('L',(w,h))
        d=ImageDraw.Draw(side)
        unit,n,m=(1.,440,10)if metric else (25.4/16,272,16)
        origin=(455.6-unit*n)*.5
        for i in range(n+1):
            x=round((origin+unit*i)*20)
            major=i%m==0
            length,width,ink=(13.5,.85,255)if major else (9.9,.52,241)if i%(m//2)==0 else (7.1,.32,224)if not metric and i%4==0 else (5.6,.235,214)
            d.line((x,7,x,round(length*20)),width=round(width*20),fill=ink)
            if major:
                txt=str(i//m)
                # 数字の幅を10mmピッチに収め、片側の余白を潰さない。
                d.text((x,369),txt,font=font,anchor='mm',stroke_width=2,fill=255)
        if not metric:side=side.transpose(Image.Transpose.ROTATE_180)
        paper=ImageChops.lighter(paper,side)
    paper.save(Path(__file__).with_name('graduations.png'))
if __name__=='__main__':build()
