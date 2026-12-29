"""検品用一覧。場面の読め方を幅240pxで確認する。"""
import sys
from PIL import Image,ImageDraw
from boards import V5
from timing import output,GATE


def sheet(folder,keys,width,name):
    tile_w=width
    tile_h=round(width*9/16)
    cols=3 if width>300 else 6
    rows=(len(keys)+cols-1)//cols
    result=Image.new('RGB',(tile_w*cols,tile_h*rows))
    for j,n in enumerate(keys):
        path=folder/f'frames/{n:04}.png'
        if not path.exists():continue
        tile=Image.open(path).resize((tile_w,tile_h),Image.Resampling.LANCZOS)
        ImageDraw.Draw(tile).text((4,4),f'F{n}',font_size=14,stroke_width=1,stroke_fill='black')
        result.paste(tile,((j%cols)*tile_w,(j//cols)*tile_h))
    result.save(folder/f'qa/{name}.jpg',quality=97)


if __name__=='__main__':
    root=V5/sys.argv[1]
    sheet(root,sorted(map(output,GATE)),240,'overview')
    sheet(root,[432,451,468],400,'seed')
    sheet(root,[598,630,649,678,685,688,697,706,724],480,'shoulder')
