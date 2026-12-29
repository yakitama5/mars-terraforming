"""笠の縁と電球を補間なし2倍で比較。"""
from compare import ROOT,Image,ImageDraw
import sys

def loupe(before,after):
    board=Image.new('RGB',(1200,1120),'#111921')
    d=ImageDraw.Draw(board)
    for i,(f,x)in enumerate([(110,130),(120,140),(130,140),(190,3)]):
        for j,take in enumerate([before,after]):
            im=Image.open(ROOT/take/'frames'/f'{f:04}.png').convert('RGB')
            tile=im.crop((x,298,x+296,421))
            board.paste(tile.resize((592,246),Image.Resampling.NEAREST),(600*j,280*i+28))
            d.text((600*j+6,280*i+5),f'{take}   /   F{f}    /    2x',font_size=17)
    board.save(ROOT/after/'rim.png')
if __name__=='__main__':loupe(*sys.argv[1:])
