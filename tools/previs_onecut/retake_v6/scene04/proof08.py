"""測定者が本編と別角度の両方をたどるための証跡。"""
from stroke08 import study,extent
from bearing08 import bearing
from fitting import ROOT,OLD,json,np,Patches
from PIL import Image,ImageDraw
from compare import compare
from itertools import combinations
import sys

def inventory(take):
    dest=ROOT/take
    rows=json.loads((dest/'report.json').read_text())
    topo=np.load(OLD/'topology.npz')
    scene=np.load(ROOT/'fit49/layout.npz')
    inventory={}
    for key in ('books','lamp','slide','mug','square','compass','dividers'):
        p=scene[key].astype('d')
        t=scene[key+'_tri']
        obj=inventory[key]=Patches(t,np.arange(len(t)))
        obj.update(p)
    result={}
    labels=topo['labels']
    distal={k:np.isin(labels,[f'L_{k}2',f'L_{k}3'])for k in ('Thumb','Index','Mid','Ring','Pinky')}
    for path in sorted(dest.glob('0*.npz')):
        f=int(path.stem)/32.
        row=result[f]={}
        sample=np.load(path)
        for tag,mesh in [('pen','pencil'),('rule','ruler')]:
            t=topo[mesh]
            patch=Patches(t,np.arange(len(t)))
            patch.update(sample[tag].astype('d'))
            for name,item in inventory.items():row[tag+'/'+name]=patch.gap(item)
        p=sample['xyz'].astype('d')
        t=sample['tri']
        pieces={}
        for key,mask in distal.items():
            item=pieces[key]=Patches(t,mask[t].all(1))
            item.update(p)
        for a,b in combinations(pieces,2):row[a+'/'+b]=pieces[a].gap(pieces[b])
    assert min(min(m.values())for m in result.values())>0
    (dest/'clearance.json').write_text(json.dumps(result,indent=2))
    print('Min desk gap mm (cap at 30)',min(v for m in result.values()for k,v in m.items()if k.startswith(('pen/','rule/'))))
    print('Min distal gap mm',min(v for m in result.values()for k,v in m.items()if not k.startswith(('pen/','rule/'))))
    img=Image.new('RGB',(1510,900),'#152336')
    d=ImageDraw.Draw(img)
    def chart(x,y,a,b,maximum,title,series):
        d.text((x,y-39),title,font_size=21)
        for f in range(a,b+1,5):
            u=x+595*(f-a)/(b-a)
            d.text((u-10,y+292),str(f),font_size=14)
            d.line((u,y,u,y+280),fill='#384657')
        for h in np.linspace(0.,maximum,5):
            yy=y+280*(1-h/maximum)
            d.line((x,yy,x+595,yy),fill='#384657')
            d.text((x-57,yy-7),f'{h:.2f}',font_size=14)
        for j,(label,fn) in enumerate(series):
            color=['#ffb16a','#72d7eb','#b7e487'][j]
            d.text((x+200*j,y+320),label,font_size=17,fill=color)
            data=[(x+595*(r['f']-a)/(b-a),y+280*(1-fn(r)/maximum)) for r in rows if a<=r['f']<=b]
            d.line(data,fill=color,width=3)
    chart(88,64,260,335,9.,'Clearance over vellum   /   mm',[(k,lambda r,k=k:r['pads'][k])for k in ('Ring3','Pinky3')])
    chart(839,64,260,335,31.,'Left PIP flexion   /   degrees',[(k,lambda r,k=k:-r['angles'][k][0])for k in ('L_Ring2','L_Pinky2')])
    chart(88,504,305,325,70.,'Lift   /   mm',[('Tip',lambda r:r['tip'][2]*1000-782.5),('Guide (cap 30)',lambda r:r['guide_mm'])])
    chart(839,504,105,135,6.,'Thinking   /   gap in mm',[(k,lambda r,k=k:r['d'][k+'/face'])for k in ['LIndex','LThumb','LMid']])
    img.save(dest/'response.png')
    img.resize((755,450)).save(dest/'response-small.png')

def verify(take):
    widths=study(take)
    bearing(take)
    inventory(take)
    d=widths[take]
    assert d['worst_fixed350']['visible_area_ratio']>.5
    assert all(m['visible_area_ratio']>.5 for m in d['cuts'].values())
    assert d['draw_digit_mm']['Ring3'][0]>0.
    assert d['support'][0]>.05 and d['support'][-1]<.65
if __name__=='__main__':
    if len(sys.argv)==2:verify(sys.argv[1])
    else:
        take=sys.argv[2]
        compare('gesture04',take,'frames:120,230,270,290,307,312,315,318,325,350')
        compare('gesture04',take,'trace:290,307,325;side:307,312,315,318,325;cuff:307,325,350','details-')
        study(sys.argv[1],take)
