"""小指側面の最低点と輪郭を前版と同じ座標のまま重ねる。"""
from sections import ROOT,OLD,json,np
from seattools04 import hull
from PIL import Image,ImageDraw
import sys
def plot(take):
    assert take.startswith('motion09')
    base=ROOT/take
    frames=[270,280,285,286,287,290,307,312]
    tags=np.load(OLD/'topology.npz')['labels']
    image=Image.new('RGB',(1400,1650),'#111c29')
    draw=ImageDraw.Draw(image)
    draw.text((25,18),'Right hand    /    common lateral elevation      /     mm above sheet     /     30 fps',font_size=22)
    draw.text((920,18),'motion08',font_size=20,fill='#ffac71')
    draw.text((1140,18),'motion09',font_size=20,fill='#8ee2d1')
    # 旧版で未保存の時刻はbefore09の再評価。
    baseline=ROOT/'motion08'
    counter={}
    for i,f in enumerate(frames):
        x=15+696*(i%2)
        y=66+394*(i//2)
        img=Image.new('RGB',(680,380),'#182638')
        layer=ImageDraw.Draw(img)
        path=f'{32*f:07}.npz'
        q=np.load(base/path)['xyz']*1000.
        finger=np.isin(tags,['R_Pinky3'])
        direction=np.array([.70710678,-.70710678,0.])
        x0=np.mean(q[finger]@direction)
        def u(pts):
            return np.stack((pts@direction-x0,pts[:,2]-782.5),1)
        def px(pts):
            return np.asarray(pts)*[5.,-5.]+[365.,346.]
        for j in range(-6,7):
            layer.line([(365.+50*j,42),(365.+50*j,372)],fill='#283c4a')
        for h in range(0,61,10):
            line=346.-h*5
            layer.line([(35,line),(676,line)],fill='#283c4a'if h else'#a6b5c7')
            layer.text((6,line-7),str(h),font_size=13)
        old=baseline if (baseline/path).exists()else ROOT/'motion09control'
        prior=(old/path).exists()
        layer.text((12,11),f'F {f}   '+(''if prior else' /    current only'),font_size=17)
        d=counter[f]={}
        if prior:
            b=np.load(old/path)['xyz'].astype(float)
            a=np.load(base/path)['xyz'].astype(float)
            dist=np.linalg.norm(a-b,axis=1)*1000.
            d['delta_mm']={key:float(dist[tags=='R_'+key].max()) for key in ('Pinky3','Ring3','Mid3','Index3','Thumb3')}
        for folder,c in [(old,'#f1a978'),(base,'#8ee2d1')]:
            if not (folder/path).exists():continue
            pts=np.load(folder/path)['xyz']*1000.
            for key in ['Ring','Pinky']:
                for j in [1,2,3]:
                    coords=u(pts[tags=='R_'+key+str(j)])
                    lines=px(hull(coords))
                    layer.line(list(map(tuple,lines))+[tuple(lines[0])],fill=c,width=2)
                    if j==3:
                        low=coords[np.argmin(coords[:,1])]
                        d[folder.name+key]=low.tolist()
                        x1,y1=px(low)
                        layer.ellipse((x1-3,y1-3,x1+3,y1+3),fill=c)
        layer.rectangle((0,0,680,33),fill='#182638')
        layer.text((12,11),f'F {f}',font_size=17)
        layer.text((318,10),'   '.join(f'{key} {d[take+key][1]:.2f}'for key in ('Ring','Pinky')),font_size=17)
        image.paste(img,(x,y))
    image.save(base/'lateral.png')
    image.resize((700,825)).save(base/'lateral-small.png')
    (base/'low09.json').write_text(json.dumps(counter,indent=2))
if __name__=='__main__':plot(sys.argv[1])
