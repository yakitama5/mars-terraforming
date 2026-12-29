"""Shelf断面とlampの反射源を未加工PNGで比較。照明を分けた対照画像は任意。"""
from after09 import read,measure,compare,board,ROOT,Image,ImageDraw,np,json
from tailoring_review import slice_mesh
import sys
def shelf(before='fit47',after='fit49'):
    img=Image.new('RGB',(1800,840),'#121b27')
    dr=ImageDraw.Draw(img)
    summary={}
    for j,name in enumerate((before,after)):
        data=np.load(ROOT/name/'room.npz')
        stats=json.loads((ROOT/name/'room.json').read_text())
        gaps=stats['book_gaps']
        report=summary[name]=dict(objects=len(stats['bounds']),intersection={k:v for k,v in stats['cross'].items() if 'Books' in k},
            clearance_mm={k:max(v)for k,v in gaps.items()})
        for i,(side,z) in enumerate([('Hi',1935.1),('Lo',875.1)]):
            y=210*(2*j+i)
            dr.text((24,y+6),f'{name}  /  {side}  /  Z {z:.1f}mm   |   grid 20 mm',font_size=17)
            for k in range(60):dr.line((30*k,y+35,30*k,y+204),fill='#293749')
            for suffix,c in zip('ACB',['#77d4ed','#f4c777','#71eab7']):
                key='WS_LeftBooks_'+side+'_'+suffix+'_M0'
                lines=slice_mesh(data[key],data[key+'_t'],2,z)
                for a,b in lines[:,:,[1,0]]*[1.5,-1.5]+[-720.,y+38.-1040*1.5]:
                    dr.line((tuple(a),tuple(b)),fill=c,width=2)
    assert len(summary[before]['intersection'])>4 and not summary[after]['intersection']
    from seattools04 import review
    support=summary[after]['support']={}
    for name in data.files:
        if 'Books' in name and not name.endswith('_t'):
            support[name]=review(data[name].astype(float),data[name+'_t'])
    print('Minimum 1mm margin',min(r['tests']['1.0']['margin']for r in support.values()))
    img.save(ROOT/after/'books.png')
    (ROOT/after/'books.json').write_text(json.dumps(summary,indent=2))
def measurement(name,full):
    result=measure(name) if full else {}
    for key,group,f,box in WINDOWS:
        if not full and (group,f) not in [('lamp',120),('frames',325)]:continue
        p=np.asarray(read(name,group,f).crop(box),dtype=float)
        y=p@[.2126,.7152,.0722]
        d2=np.abs(np.diff(y,2,axis=0))
        result[key]=dict(white248=int((p.min(2)>=248).sum()),p95=float(np.percentile(y,95)),
                         p99=float(np.percentile(y,99)),detail=float(d2.mean()),peak=float(y.max()),
                         rgb=p.mean((0,1)).tolist())
    return result
WINDOWS=[
    ('rim','lamp',120,(1080,245,1145,300)),('rim325','frames',325,(12,214,19,240)),
    ('arrow','lamp',120,(378,142,411,177)),('ferrule','lamp',120,(345,267,468,310)),
    ('spines','lamp',120,(0,575,201,701)),('shelf','frames',120,(0,408,205,508)),
    ('neck','neck',120,(702,199,1052,455))]
def check():
    detail='frames:120,230,325;rose:120;neck:120;lamp:120'
    compare('walnut10','walnut11',detail)
    compare('night09','night10',detail,'revision-')
    compare('walnut11','night10',detail)
    board('walnut11','night10')
    names=['night09','night10','walnut10','walnut11']
    for ctrl in ('stripoff','milkoff'):
        if (ROOT/ctrl/'frames/0325.json').exists():
            compare('night10',ctrl,'lamp:120;frames:325')
            names.append(ctrl)
    rows={}
    sheet=Image.new('RGB',(410*len(names),1580),'#121b27')
    draw=ImageDraw.Draw(sheet)
    for i,name in enumerate(names):
        rows[name]=measurement(name,i<4)
        print(name,rows[name]['rim']['white248'],rows[name]['rim325']['white248'])
        x=410*i+4
        for (key,g,f,b),y,s in zip(WINDOWS,[0,300,600,828,996,1276,1540],[5,10,5,3,2,1,1]):
            if key not in rows[name]:continue
            if key=='neck':continue
            a=read(name,g,f).crop(b)
            sheet.paste(a.resize((a.width*s,a.height*s),0),(x,y+24))
            draw.text((x,y+2),name+'    '+key,font_size=16)
    assert rows['night09']['rim']['white248']==589
    sheet.save(ROOT/'night10/highlight.png')
    (ROOT/'night10/highlight.json').write_text(json.dumps(dict(windows=WINDOWS,values=rows),indent=2))
if __name__=='__main__':
    shelf()
    if len(sys.argv)==1:check()
