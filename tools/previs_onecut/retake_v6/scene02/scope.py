"""進入の前後と踏圧の区別を一枚で照合するための検査図。"""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont
from board import DEST,read


def render(name):
    here=DEST/name
    check=read(here/'qa/impact.json')
    reed=read(here/'reed.json')
    page=Image.new('RGB',(1560,960),'#111b24')
    pen=ImageDraw.Draw(page)
    amber='#FFCB83'
    teal='#87DFCC'
    fog='#92A7B9'
    white='#EDEFEF'
    def write(x,y,s,size=20,color=white,weight=4,anchor='la'):
        f=next(Path('/System/Library/Fonts').glob(f'ヒ*ック W{weight}.ttc'))
        pen.text((x,y),s,font=ImageFont.truetype(str(f),size),fill=color,anchor=anchor)
    write(46,34,'草原　/　足が草に触れるまで',34,weight=6)
    write(1512,46,f'{name}    •    Scene 2    /    30 fps    /    1コマを8分割して検査',19,fog,anchor='ra')
    for j,n in enumerate((535,536,537,541)):
        x=46+368*j
        page.paste(Image.open(here/f'frames/{n:04}.png').resize((361,203),Image.Resampling.LANCZOS),(x,108))
        write(x,319,f'F{n}',18,fog)
    def graph(left,top,title,lower,upper,step,curves):
        write(left,top,title,23,weight=6)
        x0,y0,w,h=left,top+61,650,160
        def xy(t,x):return x0+w*(t-lower)/(upper-lower),y0+h*(1-x)
        for n in range(5):
            y=y0+h*n/4
            pen.line((x0,y,x0+w,y),fill='#2B3A48')
        for t in range(lower,upper+1,step):
            x,y=xy(t,0)
            write(x,y+9,f'F{t}',15,fog,anchor='ma')
        for i,(label,color,q) in enumerate(curves):
            pen.line([xy(t,x) for t,x in q if lower<=t<=upper],fill=color,width=4,joint='curve')
            write(x0+330*i,y0+h+47,label,18,color)
    graph(70,378,'体表に遮られた視線の割合　/　0〜100%',534,542,1,
        [('前回　oat04',fog,check['coverage_before']),('三脚の移設後',teal,check['coverage_after'])])
    graph(830,378,'主穂の曲げと足裏からの圧力　/　0〜100%',537,543,1,
        [('押しのけによる曲げ（94°基準）',amber,[(r['frame'],r['branch_deg']/94) for r in reed]),
         ('根への踏圧',teal,[(r['frame'],r['pressure']) for r in reed])])
    for i,(heading,number,detail) in enumerate((
        ('体表と近面中心の最小距離',f"{check['closest_m'][1]*1000:.1f} mm",f"毛を含む近面の交差  {check['near_intersections']}件 / {check['exposure_checks']}時点"),
        ('茎に初めて触れる',f"F{check['first_stem_contact']}",'風以外の動きは接触から'),
        ('根への踏圧が始まる','F541',f"直前までの先行倒れ  {check['premature_steppe_stems']} 株"),
        ('踏み込んだ後の穂の高さ',f"{check['post_height_m']*1000:.1f} mm",'右前足の底面内に根を固定'))):
        x=46+368*i
        pen.line((x,731,x+333,731),fill='#405568')
        write(x,757,heading,19,fog)
        write(x,799,number,36,teal if i%2==0 else amber,6)
        write(x,867,detail,18)
    write(46,920,'遮蔽率は画面を32×18に分けて体表に当たった視線の割合。画像の暗部率とは別に測定。',16,fog)
    page.save(here/'qa/scope.png')


if __name__=='__main__':render(sys.argv[1])
