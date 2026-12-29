"""各部材の真上からの輪郭、下端の支持領域と重心、製図コンパスの横からの接地。"""
from seattools04 import ROOT,np,json
from PIL import Image,ImageDraw
import sys
def report(take):
    folder=ROOT/take
    data=json.loads((folder/'support.json').read_text())
    doc=Image.new('RGB',(1580,1616),'#101a26')
    p=ImageDraw.Draw(doc)
    p.text((20,14),'Bearing area at 0.01 mm    /    warm dot = projected centroid    /    signed clearance in mm',font_size=22)
    for i,(key,item) in enumerate(data.items()):
        new=item['after']
        old=item['before']
        for j,(tag,version) in enumerate([('layout_old',old),('layout',new)]):
            a=np.load(folder/(tag+'.npz'))
            xy=a[key][:,:2]*1000.
            cx,cy=xy.mean(0)
            k=2*(i%2)+j
            x=394*k+10
            y=60+303*(i//2)
            center=(xy.max(0)+xy.min(0))*.5
            scale=np.min([349.,220.]/np.ptp(xy,0))
            def px(points):return (np.array(points)-center)*[scale,-scale]+[x+191,y+146]
            p.rectangle((x,y,x+382,y+292),fill='#182532')
            dots=px(xy).round().astype(int)
            for face in dots[a[key+'_tri']].reshape(-1,6).tolist():p.polygon(face,fill='#384757')
            hull=version['tests']['0.01']
            pts=px(hull['points'])
            if len(pts)>=3:
                p.polygon(pts.ravel().tolist(),fill='#23575e',outline='#73dbc9',width=2)
            for h,w in pts:p.ellipse((h-2,w-2,h+2,w+2),fill='#a6efe7')
            u,v=px(version['centroid'][:2])
            p.ellipse((u-5,v-5,u+5,v+5),fill='#ffd483',outline='#0f1620')
            p.text((x+14,y+8),f"{key}    /    {('before','after')[j]}",font_size=18)
            margin=hull['margin']
            amount=f'{margin:+.3f} mm' if margin!=-999. else 'point or edge'
            p.text((x+14,y+264),amount,fill=('#a6efe7'if margin>=0 else '#f79079'),font_size=17)
    p.text((20,1294),'Dividers    /    side view    /    desk surface = 0 mm',font_size=20)
    for i,tag in enumerate(['layout_old','layout']):
        a=np.load(folder/(tag+'.npz'))
        yz=(a['dividers'][:,1:]-[0.,.78])*1000
        y0=yz[:,0].mean()
        x=782*i+392
        q=np.rint((yz-[y0,0.])*[4.12,-4.12]+[x,1560]).astype(int)
        p.line([x-373,1560,x+373,1560],fill='#73dbc9',width=2)
        for face in q[a['dividers_tri']].reshape(-1,6).tolist():p.polygon(face,fill='#c0aa7f')
        p.text((x-370,1575),('before','after')[i],font_size=17)
    doc.save(folder/'grounded.png')
    doc.resize((790,808)).save(folder/'grounded-small.png')
if __name__=='__main__':report(sys.argv[1])
