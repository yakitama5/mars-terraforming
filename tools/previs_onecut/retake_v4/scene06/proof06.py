"""原画の署名・起動ログと透過の測光を照合。"""
from base06 import *
from proof05 import collect,pair,sheet,plot,y,dist
from gate06 import film,source,GAIN
from PIL import Image,ImageDraw
import numpy as np
def capture(folder,partial=False):
    qa=folder/'qa';qa.mkdir(exist_ok=True)
    rows=collect(folder,partial)
    shots={}
    for name,row in rows.items():
        meta=read((folder/name).with_suffix('.json'))
        cfg=folder/('camera.json'if 'camera'in meta else row['group']+'.json')
        if cfg.name not in shots:
            setup=read(cfg)
            assert setup['blender']=='5.3.1' and setup['oidn_gpu']and setup['tree'] and setup['view']=='AgX'
            for k,v in setup['sources'].items():assert sha(BASE/k)==v,k
            if cfg.name=='camera.json':
                for k,v in setup['inputs'].items():assert sha(BASE/k)==v,k
            else:assert sha(HOME/'input.json')==setup['inputs']
            shots[cfg.name]=sha(cfg)
        assert meta['identity']==shots[cfg.name]
        setup=read(cfg)
        assert len(row['samples'])==1 and setup['samples']==meta['samples'],(name,row['samples'])
        count=int(row['samples'][0])
        if setup['adaptive']:assert setup['minimum']<=count<=meta['samples'],(name,count)
        else:assert count==meta['samples'],(name,count)
        row.update(source=meta['identity'],npz=meta['linear']['npz'])
        if 'camera'in meta:
            assert meta['G']==G0+row['frame'] and meta['optics']['film']['clock']==meta['G']
            cam=meta['camera']
            assert cam['fps']==30 and cam['shutter_frames']==.5 and cam['shutter_position']=='CENTER'
            assert cam['global_time_s']==(meta['G']-1)/30
        if 'ghost_file'in meta['linear']:assert sha((folder/name).with_suffix('.npy'))==meta['linear']['ghost_file']
    groups={}
    for k in sorted({r['group']for r in rows.values()}):
        times=[r['seconds']for r in rows.values()if r['group']==k]
        groups[k]=dict(n=len(times),total=sum(times),mean=np.mean(times),median=np.median(times),max=max(times))
    if not partial:
        dump(qa/'capture.json',dict(logs={l.name:sha(l)for l in folder.glob('*.log')},frames=rows,identity=shots,groups=groups))
    print('VERIFIED proofs',folder.name,groups,flush=True)
    return rows
def image(folder,t,group='main'):
    return Image.open(folder/group/f'{t:04}.png').convert('RGB')
def ranges(v):
    return dict(min=float(v.min()),mean=float(v.mean()),max=float(v.max()),sigma=float(v.std()))
def intensity(v,scale=1.):
    return Image.fromarray(np.clip(v*255*scale,0,255).astype('uint8'))
def smoke(atm,full=True):
    captures=capture(atm,not full)
    qa=atm/'qa'
    t0=image(atm,0,'front')
    comparison={k:pair(t0,image(LAST5,263,k))for k in ['clamp/isolated','frames']}
    with np.load(atm/'front/0000.npz')as f,np.load(LAST5/'clamp/isolated/0263.npz')as g:
        comparison.update({k:dist(f[k]-g[k])for k in ('F','combined')})
    report=[];show=[]
    for i in range(30):
        if not (atm/f'screen/{i:04}.json').exists():break
        cold,T,flare,ids=source(atm,i,control=True)
        raw=np.load(atm/f'screen/{i:04}.npz')
        measured=raw['T']
        residual=raw['F'][:,:,:3]-(measured+raw['front'])
        assert np.max(np.abs(residual))<.0001
        meta=read(atm/f'screen/{i:04}.json')['state']
        depth=meta['front']['actual_depth']
        limit=np.exp(-2.04*depth*(1-np.asarray([.095,.073,.067])))
        ty=y(T)
        # 9点中央値との差で高周波のゆらぎを記録。雲の境界の真の勾配を含む上限側。
        hp=ty[1:-1,1:-1]-.25*(ty[:-2,1:-1]+ty[2:,1:-1]+ty[1:-1,:-2]+ty[1:-1,2:])
        row=dict(t=i,n=i+360,K=i+899,G=G0+i,depth=depth,bound=limit.tolist(),excess=int((T>limit*1.00001+1.e-8).sum()),
           T=ranges(T),measured=ranges(measured),float_excess=int((measured>1).sum()),raw_excess_count=int((measured>limit).sum()),difference=ranges(measured-T),high_frequency=ranges(hp),edges=[ranges(v)for v in (T[:12],T[-12:],T[:,:12],T[:,-12:])],backlit=ranges(T[340:580,80:360]),
           F=ranges(cold),ghost=ranges(flare),groups=dist(residual),film=meta['film'],hashes=ids)
        report.append(row)
        raw.close()
        if i in (0,7,9,10,11,12,13,14,15,16,18,23,27,29):
            show.extend([(f't{i} F',image(atm,i,'front')),(f"T {row['T']['mean']:.6f}",intensity(T)),('32x HF',intensity(np.repeat((.5+32*hp)[:,:,None],3,2)))])
        print('STEP T',i,T.min(),T.mean(),T.max(),row['high_frequency']['sigma'],row['groups']['maximum'],flush=True)
    if full:
        assert len(report)==30
        dump(qa/'transmission.json',dict(same_time=comparison,rows=report))
        for j in range(0,len(show),12):
            sheet(qa/f'transmission{j//12}.jpg','動く煙の原板と線形透過率、隣接差を32倍にした高域',show[j:j+12],3,(460,259))
        x=list(range(30))
        plot(qa/'smoke.png','光路と時刻の独立検査　透過率・輝度・吸収・粒状性',x,[
          ('T',{k:[r['T'][k]for r in report]for k in ('min','mean','max')}),
          ('log10',{k:np.log10(np.maximum(1.e-12,v))for k,v in [('T peak',[r['T']['max']for r in report]),('bound',[max(r['bound'])for r in report])]}),
          ('linear',{k:[r[k]['mean']for r in report]for k in ('T','F','ghost')}),
          ('T high freq',dict(rms=[r['high_frequency']['sigma']for r in report]))],[0,10,14,16,29])
    return report
if __name__=='__main__':
    action,folder,*args=sys.argv[1:]
    if action=='smoke':smoke(HOME/folder,not args)
    elif action=='capture':capture(HOME/folder,bool(args))
