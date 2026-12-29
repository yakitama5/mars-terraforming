"""I07f。右手の接地部、袖口、線を同じ時刻のmotion08と比較。"""
from sections import ROOT,OLD,np,json
from pathlib import Path
from PIL import Image,ImageDraw
from stroke09 import study
from fitting import Patches
import hashlib,sys
HERE=Path(__file__).resolve().parent
def checks(take):
    assert take=='motion09'
    folder=ROOT/take
    rows=json.loads((folder/'report.json').read_text())
    prev=json.loads((ROOT/'motion08/report.json').read_text())
    assert len(rows)==1610 and [r['f'] for r in prev]==[r['f']for r in rows]
    assert all(not r['issues'] and not any(r['inside'].values()) for r in rows)
    active=[r for r in rows if 247<=r['f']<=320]
    draw=[r for r in active if 269<=r['f']<=307.5]
    def limits(values):
        a=list(values)
        return [round(float(x),6)for x in [min(a),max(a)]]
    def near(r,part):
        return min(v[0]for k,v in r['floor'].items()if k.endswith('/'+part))
    def angles(r,key):return [r['angles']['R_'+key+str(i)][0]for i in range(1,4)]
    pick=[269,270,275,280,283,284,285,286,287,288,290,300,307,307.5,308,312,315,318,325]
    log={}
    for r in rows:
        if r['f'] not in pick:continue
        rec=log[r['f']]={k:near(r,k)for k in ['RHand','RElbow','band']}
        rec.update(r['tips09'])
        for finger in ['Pinky','Ring']:rec[finger]=angles(r,finger)
    swings={}
    for key in ['Pinky','Ring']:
        a=np.array([angles(r,key)for r in draw])
        t=np.array([r['f']for r in draw])
        swings[key]=dict(variation=np.ptp(a,0).tolist(),first_relax=t[(a[0,1]-a[:,1])>.25][0],
            speed_max=(np.abs(np.diff(a,axis=0))/np.diff(t)[:,None]*30.).max(0).tolist(),
            min_after_contact=limits(r['tips09']['R_'+key+'3']for r in draw if r['f']>=287))
    def deviation(fn):
        return float(np.max(np.abs(np.asarray([fn(r)for r in rows])-np.asarray([fn(r)for r in prev]))))
    delta={key:deviation(lambda r:r['arms'][key][0])*1000 for key in draw[0]['arms']}
    delta.update(tip=1000*deviation(lambda r:r['tip']),ruler=1000*deviation(lambda r:r['ruler'][0]),
            wrist_deg=deviation(lambda r:r['wrist']['R']['bend']),left_deg=deviation(lambda r:[r['angles'][k] for k in sorted(r['angles'])if k.startswith('L_')]))
    gaps={k:dict(hits=sum(r['free09'][k][0]for r in active),range_mm=limits(r['free09'][k][1]for r in active))for k in active[0]['free09']}
    assert all(not g['hits']for g in gaps.values())
    confidence=limits(min(near(r,'RHand'),near(r,'band'))for r in draw)
    transition=next(r['f']for r in draw if r['tips09']['R_Pinky3']<=near(r,'band'))
    cuffs={}
    for path in sorted(folder.glob('0*.npz')):
        m=np.load(path)
        t=m['band_tri']
        a=Patches(t,np.arange(len(t)))
        a.update(m['band'].astype(float))
        cuffs[int(path.stem)/32]=a.gap(a,True)
    assert min(cuffs.values())>=0.
    summary=dict(samples=len(rows),stroke=len(draw),active=len(active),angles=swings,relative_to_motion08=delta,digit_pairs=gaps,
        gap_of_nearer_hand_or_cuff_mm=confidence,first_pinky_below_cuff=transition,cuff_self_mm=cuffs,frames=log,
        guide_mm=limits(r['guide_mm']for r in draw),paper_mm=limits(r['floor']['paper/pencil'][0]for r in draw))
    (folder/'hand09.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps({k:v for k,v in summary.items()if k not in ('frames','cuff_self_mm')}))
    print('Earliest support change',transition)
    assert swings['Pinky']['first_relax']<swings['Ring']['first_relax'] and max(delta.values())<.01
    graph(draw,prev,folder,near)
    widths=study(take)[take]
    print('visible',[widths['cuts'][f]['visible_area_ratio']for f in [290,307,315,325,360]])
    files=[folder/'report.json',ROOT/'turnbackF.npz',ROOT/'motion08/report.json',*sorted(folder.glob('0*.npz'))]
    manifest={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest()for path in files}
    path=HERE/'input09.json'
    if path.exists():assert json.loads(path.read_text())==manifest
    else:path.write_text(json.dumps(manifest,indent=2))
def graph(draw,prev,folder,near):
    pic=Image.new('RGB',(1480,860),'#131d29')
    d=ImageDraw.Draw(pic)
    ref={r['f']:r for r in prev}
    def panel(x,y,title,lines,minimum,maximum):
        d.text((x,y-39),title,font_size=20)
        for f in (270,275,280,285,290,295,300,305):
            u=x+15*(f-269)
            d.text((u-13,y+258),str(f),font_size=14)
            d.line((u,y,u,y+250),fill='#334352')
        for v in np.linspace(minimum,maximum,5):
            py=y+250*(maximum-v)/(maximum-minimum)
            d.line((x,py,x+579,py),fill='#334352')
            d.text((x-45,py-8),f'{v:.1f}',font_size=14)
        for j,(tag,fn) in enumerate(lines):
            col=['#8de0ff','#ffb681','#b9df98','#e4a4c8'][j]
            d.text((x+145*j,y+287),tag,font_size=17,fill=col)
            d.line([(x+15*(r['f']-269),y+250*(maximum-fn(r))/(maximum-minimum))for r in draw],fill=col,width=3)
    for i,k in enumerate(('Pinky','Ring')):
        panel(85+720*i,66,k+'    /    delta from motion08, deg',[(key,lambda r,n='R_'+k+str(j+1):r['angles'][n][0]-ref[r['f']]['angles'][n][0])for j,key in enumerate(['MCP','PIP','DIP'])],-5,7)
    panel(85,480,'Distal pads    /    paper clearance, mm',[(k,lambda r,k=k:r['tips09']['R_'+k+'3'])for k in ['Pinky','Ring']],0,18)
    panel(805,480,'Support transfer    /    nearest gap, mm (cut at 2)',[(k,lambda r,k=k:min(2.,near(r,k)))for k in ['RHand','band','RElbow']],0,2.)
    pic.save(folder/'support09.png')
if __name__=='__main__':checks(sys.argv[1])
