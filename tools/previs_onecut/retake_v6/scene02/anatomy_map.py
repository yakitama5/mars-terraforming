"""同じ原画の光線で腕・革のウェイト、体表・毛を比較。"""
from board import DEST
import numpy as np,sys,json
from PIL import Image,ImageDraw

def check(take):
    out=DEST/take
    page=Image.new('RGB',(1230,1460),'#15202b')
    pen=ImageDraw.Draw(page)
    y=0
    metrics={}
    for n in (639,685,541,612,649):
        source=np.load(out/f'{n}.npz')
        x0,y0=source['origin']
        m=source['pixels']
        img=Image.open(DEST/f'sun04/frames/{n:04}.png').convert('RGB')
        hh,ww=m.shape[:2]
        q=img.crop((x0,y0,x0+ww,y0+hh))
        page.paste(q,(0,y+20))
        pen.text((0,y),f'F{n}   sun04    xy {x0}, {y0}',fill='white')
        surface=m[:,:,0].astype(int)
        if n in (639,685):
            for j,(a,b) in enumerate(((2,3),(5,6))):
                v=np.maximum(m[:,:,[a,b,4]],0)
                page.paste(Image.fromarray(np.uint8(v.clip(0,1)*255)),((j+1)*410,y+20))
            pen.text((410,y),'Red = arm    Green = mantle    Blue = russet',fill='white')
            pen.text((820,y),'Red = isolated arm    Green = isolated pelt',fill='white')
            if n==639:
                for x,t,w,h in [(177,199,30,25),(170,264,30,30),(240,220,23,30),(240,166,23,30)]:
                    a=m[t-y0:t-y0+h,x-x0:x-x0+w]
                    values=a[a[:,:,0]==0,2:].mean(0)
                    metrics[f'{n} ({x},{t},{w},{h})']=dict(hunter=int((a[:,:,0]==0).sum()),arm=float(values[0]),pelt=float(values[4]))
                    print(x,t,np.round(values,3))
        else:
            colors=np.array([[207,126,59],[255,225,137],[129,175,240],[144,60,70],[30,180,60],[8,15,30]],'uint8')
            page.paste(Image.fromarray(colors[surface]),(410,y+20))
            pen.text((410,y),'Guard / under / ankle / hide / new',fill='white')
            x,t,w,h={541:(430,245,155,44),612:(614,179,48,26),649:(611,180,48,26)}[n]
            a=surface[t-y0:t-y0+h,x-x0:x-x0+w]
            metrics[f'{n} ({x},{t},{w},{h})']={k:int((a==i).sum())for i,k in enumerate(('guard','under','ankle','skin','new'))}
            for i in range(5):
                a=m[surface==i]
                if len(a):print(n,i,np.round(np.percentile(a[:,7:],[10,50,90],axis=0).ravel(),2))
        y+=hh+26
    (out/'patches.json').write_text(json.dumps(metrics,indent=2))
    page.crop((0,0,page.width,y)).save(out/'layers.png')
if __name__=='__main__':check(sys.argv[1])
