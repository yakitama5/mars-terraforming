"""カット本体の上に文字を重ねず、等倍の切り出しと縮小一覧を別に作る。"""
import os
from functools import lru_cache
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageFont, ImageDraw

BG = '#0c1119'
ACCENT = '#eaa065'
WHITE = '#edf2f7'
GREY = '#a3b1c6'
COLORS = ['#ff9668','#61dcbd','#70bcff','#edcb79','#c5a4ff','#dc8db2']
FONT=os.environ.get('PREVIS_FONT','/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc')


@lru_cache(maxsize=20)
def font(size):
    return ImageFont.truetype(FONT,size)


def picture(path):
    a=cv2.imread(str(path),cv2.IMREAD_COLOR)
    if a is None:raise ValueError(path)
    return a


def png(path,bgr):
    path.parent.mkdir(exist_ok=True,parents=True)
    assert cv2.imwrite(str(path),bgr,[cv2.IMWRITE_PNG_COMPRESSION,3])


def fit(image,width):
    if image.shape[1]==width:return image
    new=round(width*image.shape[0]/image.shape[1])
    return cv2.resize(image,(width,new),interpolation=cv2.INTER_AREA if new<=image.shape[0] else cv2.INTER_LANCZOS4)


def crop(image,box=None):
    if not box:return image
    x,y,w,h=box
    part=image[y:y+h,x:x+w]
    assert part.shape[:2]==(h,w)
    return part


def grid(path,heading,cells,ncol,width,subtitle='',gutter=10):
    path.parent.mkdir(parents=True,exist_ok=True)
    tiles=[(label,fit(a,width)) for label,a in cells]
    height=tiles[0][1].shape[0]
    assert all(a.shape[:2]==(height,width) for _,a in tiles)
    nrow=(len(tiles)+ncol-1)//ncol
    cols=ncol*width+(ncol-1)*gutter+40
    head=90 if subtitle else 64
    step=height+41
    surface=Image.new('RGB',(cols,head+nrow*step+12),BG)
    draw=ImageDraw.Draw(surface)
    draw.rounded_rectangle((20,19,25,47),radius=2,fill=ACCENT)
    draw.text((39,16),heading,fill=WHITE,font=font(23))
    if subtitle:
        draw.text((39,53),subtitle,fill=GREY,font=font(16))
    for i,(label,a) in enumerate(tiles):
        x=20+i%ncol*(gutter+width)
        y=head+i//ncol*step
        surface.paste(Image.fromarray(cv2.cvtColor(a,cv2.COLOR_BGR2RGB)),(x,y))
        size=16
        while draw.textlength(label,font=font(size))>width and size>11:size-=1
        draw.text((x,y+height+6),label,fill=WHITE,font=font(size))
    surface.save(path,compress_level=3)


def curves(path,title,frames,groups,markers=(),note=''):
    width,left,right=1580,115,1536
    h,top=231,94
    image=Image.new('RGB',(width,h*len(groups)+top+40),BG)
    draw=ImageDraw.Draw(image)
    draw.text((28,17),title,font=font(25),fill=WHITE)
    draw.text((28,56),note,font=font(16),fill=GREY)
    t=np.array(frames)
    scale=lambda a:left+(right-left)*(a-t.min())/np.ptp(t)
    x=scale(t)
    for i,(tag,series) in enumerate(groups):
        y0=top+i*h
        a,b=y0+41,y0+h-36
        draw.text((22,y0+2),tag,fill=WHITE,font=font(18))
        column=394
        data=np.array(list(series.values()),dtype=float)
        assert data.shape==(len(series),len(frames)) and np.isfinite(data).all()
        lo,hi=float(data.min()),float(data.max())
        if hi-lo<.000001:lo,hi=lo-.5,hi+.5
        for j in range(5):
            y=a+j*(b-a)/4
            draw.line((left,y,right,y),fill='#2b384c')
            draw.text((left-12,y),f'{hi+j*(lo-hi)/4:.4g}',anchor='rm',fill=GREY,font=font(15))
        for pos in markers:
            if pos<t.min() or pos>t.max():continue
            xx=scale(pos)
            draw.line((xx,a-5,xx,b+5),fill='#536477')
            draw.text((xx,b+7),f'{pos:g}',anchor='mt',fill=GREY,font=font(14))
        for j,(label,values) in enumerate(series.items()):
            color=COLORS[j%len(COLORS)]
            draw.text((column,y0+2),label,fill=color,font=font(17))
            column+=draw.textlength(label,font=font(17))+28
            y=b-(np.asarray(values)-lo)*(b-a)/(hi-lo)
            draw.line(list(zip(x.tolist(),y.tolist())),fill=color,width=3,joint='curve')
    path.parent.mkdir(parents=True,exist_ok=True)
    image.save(path,compress_level=3)
