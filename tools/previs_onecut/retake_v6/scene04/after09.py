"""方位磁針の反射、笠の白飛び、球の上の小領域を未加工PNGから比較。"""
from compare import ROOT,np,Image,ImageDraw,json,compare
from photometry import board
from stability import evaluate

def read(take,group,f):
    return Image.open(ROOT/take/group/f'{f:04}.png').convert('RGB')

def measure(name):
    dial=np.asarray(read(name,'frames',230))[620:680,254:369].astype(int)
    r,g,b=dial.transpose(2,0,1)
    lamp=np.asarray(read(name,'lamp',120)).astype(int)
    rim=lamp[245:300,1080:1145]
    y=lamp@[.2126,.7152,.0722]
    lin=dial/255.
    lin=np.where(lin<.04045,lin/12.92,((lin+.055)/1.055)**2.4)
    bright=(b>170)&(r>135)&(b-r>10)
    return dict(ellipse_luma=float(np.mean(lin[bright]@[.2126,.7152,.0722])) if bright.any() else None,moon_pixels=int(((b>170)&(r>135)&(b-r>10)).sum()),
        dial_luma=float(np.mean(lin@[.2126,.7152,.0722])),rim_white=int(np.all(rim>=248,2).sum()),
        shaft_liner=float(y[266:274,697:704].mean()),control=float(y[266:274,676:683].mean()),
        minimum=float(y[266:274,697:704].min()))

def review():
    whole='frames:120,230,325;rose:120'
    detail=whole+';neck:120;lamp:120'
    compare('walnut09','walnut10',whole)
    compare('night07','night09',detail,'revision-')
    compare('walnut10','night09',detail)
    board('walnut10','night09')
    evaluate('walnut10','motion05')
    result={}
    panel=Image.new('RGB',(1480,1280),'#18212d')
    draw=ImageDraw.Draw(panel)
    for col,name in enumerate(['night07','night09']):
        d=result[name]=measure(name)
        print(name,d)
        x=col*740
        draw.text((x+30,12),name,font_size=21)
        for y,group,f,rect,m in [(53,'frames',230,(254,620,369,680),5),
            (370,'lamp',120,(1080,245,1145,300),5),(370,'lamp',120,(683,256,718,284),9),
            (690,'neck',120,(702,199,1052,455),2)]:
            image=read(name,group,f).crop(rect)
            panel.paste(image.resize((image.width*m,image.height*m),0),(x+(395 if m==9 else 22),y))
    assert result['night07']['moon_pixels']==1474
    panel.save(ROOT/'night09/retake.png')
    (ROOT/'night09/retake.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':review()
