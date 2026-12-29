"""光を隠す鉄骨との前後関係を5時点で積分した面積と、原画／復号画を比較する。"""
from marker_light import *
from PIL import Image,ImageDraw

TRUTH=OUT/'reviews/marker01/marker.json'

def tile(image,xy):
    side=image.shape[0]//40
    x,y=np.floor(xy).astype(int)
    return cv2.resize(image[y-side:y+side,x-side:x+side],(108,108),interpolation=cv2.INTER_NEAREST)

def compare(stage,index,version,mode='proof'):
    assert mode in ('proof','plates','decoded')
    root=book(stage,index)
    report=root/version
    log=read(report/'light.json')
    details=log['details']
    prev=read(root/f'beacon_{mode}.json') if mode!='proof' else None
    data=[]
    sheet=Image.new('RGB',(10*114,4*258+50),(17,21,25))
    pen=ImageDraw.Draw(sheet)
    pen.text((4,12),'BASE / '+mode.upper()+'    F639-678     '+stage+'     1st row = original, 2nd row = optical pass',fill='#fde8c2')
    for ring in read(TRUTH)['rows']:
        f=ring['F']
        if not 639<=f<=678:continue
        entry=details[str(f)]
        old=entry['old']
        new=prev[str(f)] if prev else entry['new']
        xy=entry['center']
        fname=f"{number(5,f):04}.png"
        d=report/'after' if mode=='proof' else root/mode
        truth=ring[stage]
        item=dict(f=f,area=truth['area'],geometry=truth['xy'])
        x0,y0=(f-639)%10*114+3,(f-639)//10*258+42
        pen.text((x0,y0),f"F{f}  {truth['area']:.2f} px2",fill='#efe7d0')
        for j,(key,r,src) in enumerate([('base',old,report/'before'),('pass',new,d)]):
            local=tile(get(src/fname),xy)
            sheet.paste(Image.fromarray(local[:,:,::-1]),(x0,y0+17+108*j))
            dist=None
            if r['xy'] and truth['xy']:
                dist=float(np.linalg.norm(np.subtract(r['xy'],truth['xy'])))
            item[key]=dict(y=r['peak'],flux=r['unit_flux'],residual=dist)
        pen.text((x0,y0+234),f"Y {old['peak']:.0f} / {new['peak']:.0f}",fill='#93ccf5')
        data.append(item)
    stats={}
    for key in ('base','pass'):
        rows=[r for r in data if r['area']>=(.43 if stage=='B' else .9675)]
        assert rows[0]['f']==642 and rows[-1]['f']==674
        y=np.array([r[key]['y']for r in rows])
        flux=np.array([r[key]['flux']for r in rows])
        geo=np.array([r['area'] for r in rows])
        d=np.array([r[key]['residual']for r in rows])
        stats[key]=dict(first=rows[0]['f'],last=rows[-1]['f'],minimum=float(y.min()),
             largest_step=float(abs(np.diff(y)).max()),median_step=float(np.median(abs(np.diff(y)))),
             unit_flux_min=float(flux.min()),unit_flux_max=float(flux.max()),
             correlation=float(np.corrcoef(flux,geo)[0,1]),residual_median=float(np.median(d)),residual_max=float(d.max()))
    path=report/f'optic_{mode}.png'
    sheet.save(path)
    print(stage,mode,[(key,[round(v,3)for v in r.values()])for key,r in stats.items()])
    dump(report/f'optic_{mode}.json',dict(inputs=[sha(TRUTH),sha(report/'light.json')],mode=mode,chart=sha(path),
            metrics=stats,records=data))

if __name__=='__main__':compare(*sys.argv[1:])
