"""同じ時計のまま画面右の白熱面積の推移を測る。熱と手前の煙を別にする。"""
from match import *
from concurrent.futures import ThreadPoolExecutor

def inspect(folder):
    rails=read(folder/'qa/rail.json')
    records=[]
    control=[]
    plots=[]
    for p in sorted((folder/'frames').glob('*.png')):
        t=signed(p)
        f=int(p.stem)
        v=t['vfx']['front']
        a=get(p)
        h,w=a.shape[:2]
        rgb=a[:,int(w*.63):,::-1].astype('f')
        y=rgb@np.array([.2126,.7152,.0722])
        r,g,b=rgb.transpose(2,0,1)
        flares=(r>207)&(r-b>79)&(r-g>19)
        saturated=(r>243)&(g>217)&(r-b>37)
        clear=(b-r>42)&(g>r)&(b>89)
        log=dict(f=f,time=(f-345)/30,x=int(w*.63),red=float(flares.mean()),white=float(saturated.mean()),
            blue=float(clear.mean()),mean=float(y.mean()),high=float(np.percentile(y,98)),hot=v['hot'],
            source=t['sha256'],gain=v['heat_gain'],density=v['actual_density'],spark=v['displaced'])
        cold=folder/'noheat'/p.name
        if cold.exists():
            old=signed(cold)
            assert old['camera']==t['camera']and old['vfx']['front']['heat_gain']==0.
            log['heat_mae']=float(cv2.absdiff(a,get(cold)).mean())
            control.append(('self-emission OFF / ON',cold,p))
        plots.append((f'F{f} Gain {log["gain"]:.4f}',p))
        records.append(log)
    assert len(control)==2
    card(folder/'heat',control)
    for i in range(0,len(plots),9):
        contact(folder/f'qa/front{i//9+1}.jpg',plots[i:i+9],3,416)
    dump(folder/'qa/heat.json',dict(coverage='right 37%',rail=sha(folder/'qa/rail.json'),samples=records))
    for k in records:print(k['f'],*[round(k[key],4)for key in ('blue','red','white','gain','mean')])
    
if __name__=='__main__':
    name=sys.argv[1]
    current=OUT/'scene05'/name
    old=OUT/'scene05'/sys.argv[2]
    (current/'heat').mkdir(exist_ok=True)
    shared=[('same exposure',p,current/'frames'/p.name)for p in sorted((old/'frames').glob('*.png'))if(current/'frames'/p.name).exists()]
    dest=current/('vs'+old.name[-2:])
    dest.mkdir(exist_ok=True)
    card(dest,shared)
    inspect(current)
