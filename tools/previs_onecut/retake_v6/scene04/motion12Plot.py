"""軌道と接触を同じ尺度で比較する。"""
from PIL import Image,ImageDraw
from motion11Delta import *
root=ROOT/'motion12'
views=json.loads((root/'projection.json').read_text())
proof=json.loads((root/'regression.json').read_text())
def draw():
    old=read('motion11')
    new=read('motion12')
    img=Image.new('RGB',(1520,1200),'#101924')
    d=ImageDraw.Draw(img)
    colors=['#6edecd','#ffb366','#e17ead']
    def panel(j,title,ts,series,lo,hi):
        x=90+752*(j%2)
        y=70+396*(j//2)
        def xy(t,v):
            return x+610*(t-ts[0])/(ts[-1]-ts[0]),y+245*(hi-v)/(hi-lo)
        d.text((x-8,y-43),title,font_size=21)
        for t in np.linspace(ts[0],ts[-1],6):
            u,v=xy(t,lo)
            d.line((u,v,u,y),fill='#354356')
            d.text((u-12,v+10),f'{t:g}',font_size=15)
        for v in np.linspace(lo,hi,6):
            u,w=xy(ts[0],v)
            d.line((u,w,u+610,w),fill='#354356')
            d.text((u-60,w-9),f'{v:.2f}',font_size=15)
        for z,(label,points)in enumerate(series):
            d.text((x+207*z,y+294),label,fill=colors[z],font_size=16)
            p=[xy(t,v)for t,v in points]
            d.line(p,fill=colors[z],width=3)
            if len(p)<28:
                for u,v in p:d.ellipse((u-3,v-3,u+3,v+3),fill=colors[z])
    face=list(range(130,161))
    lift=[f for f in new if 307.5<=f<=330]
    def both(ts,fn):
        return [(label,[(t,fn(data[t]))for t in ts])for label,data in [('motion12',new),('motion11',old)]]
    panel(0,'Jaw and left fingers   /   projected gap, px',face,[(k,[(int(f),u['gap_px'])for f,u in views[k].items()if int(f)<=160]) for k in ['motion12','motion11']],0,45)
    panel(1,'Height of left wrist above paper   /   mm',face,both(face,lambda r:r['arms']['L_Hand'][0][2]*1000-782.5),100,210)
    panel(2,'Wrist bend   /   degrees',lift,both(lift,lambda r:r['wrist']['L']['bend']),11.5,14)
    panel(3,'Index PIP angle   /   degrees',lift,both(lift,lambda r:r['angles']['L_Index2'][0]),-12,0)
    panel(4,'Index to ruler   /   mm',lift,both(lift,lambda r:r['d']['LIndex/ruler']),.25,.45)
    panel(5,'Middle finger to ruler   /   mm',lift,both(lift,lambda r:r['d']['LMid/ruler']),0,10)
    img.save(root/'curves.png')
    img.thumbnail((760,600))
    img.save(root/'thumb.png')
if __name__=='__main__':draw()
