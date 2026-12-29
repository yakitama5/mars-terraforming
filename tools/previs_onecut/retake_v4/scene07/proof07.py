"""撮影・検査光路ごとのログと原画を照合。時刻、デバイス、反射光源の不足時は停止。"""
from base07 import *
from proof06 import sheet,plot,Image,ImageDraw,y,dist,pair
import re,numpy as np
def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def pair20(a,b):
    r=pair(a,b)
    diff=y(a)-y(b)
    z=np.array([[v.mean()for v in np.array_split(strip,64,axis=1)]for strip in np.array_split(diff,36)])
    j,i=np.unravel_index(np.argmax(abs(z)),z.shape)
    r.update(tile20=dist(z),tile20_xy=[int(i),int(j)],tile20_sign=z[j,i])
    return r
def get(folder,f,g='main'):
    if g=='v3':path=MOVIE/f'{f+40:04}.png'
    elif g=='before':path=PRIOR/f'frames/{360+f:04}.png'
    elif g=='decoded':path=folder/f'decoded/{f-1:04}.png'
    else:path=folder/g/f'{f:04}.png'
    return Image.open(path).convert('RGB')
def check(folder,partial=False,verify=True):
    qa=folder/'qa';qa.mkdir(exist_ok=True)
    config=folder/'source.json'
    cfg=read(config);identity=sha(config)
    if verify:
        for k,v in {**cfg['source'],**cfg['inputs']}.items():assert sha(folder/k[4:]if k.startswith('run/')else BASE/k)==v,k
    assert cfg['blender']=='5.3.1'and len(cfg['hardware'])==1 and 'Apple M5 Pro'in cfg['hardware'][0]
    rows={};totals={};costs={}
    logs=list(folder.glob('*.log'))
    for log in logs:
        for part in log.read_text().split('BEGIN_FRAME ')[1:]:
            group,n=part.splitlines()[0].split()
            f=int(n);tag=f'SHOT {group} {f} '
            if tag not in part:continue
            block,tail=part.split(tag,1)
            path=folder/group/f'{f:04}.png'
            name=str(path.relative_to(folder))
            side=path.with_suffix('.json')
            r=read(side)
            assert name not in rows and sha(path)==r['sha256'] and r['source']==identity
            assert abs(float(tail.split()[0])-r['seconds'])<.00051 and r['group']==group and r['frame']==f and r['G']==F0+f
            state=r['state'];s=state['setting'];view=state['view']
            assert fingerprint(state)==r['state_sha'] and fingerprint(r['after'])==r['after_sha']
            assert s['device']=='GPU'and s['oidn_gpu']and s['denoiser']=='OPENIMAGEDENOISE' and not s['persistent'] and s['tree']
            assert s['shutter']==[True,'CENTER',.5]and s['fps']==[30,1.]and s['view']=='AgX'and s['look']=='AgX - Medium High Contrast'
            assert view['camera']['frame']==f and state['sensor']['film']['clock']==r['G']
            assert r['after']['camera']==view['camera']
            passes=len(view['layers'])
            gpu={}
            for word in ['Path tracing on:','Denoising on:']:
                dev=[p.split('|')[-1].strip()for p in block.splitlines()if word in p]
                assert len(dev)==passes and all('(Metal)'in p and 'Apple M5 Pro'in p for p in dev),(name,word,dev)
                gpu[word]=dev
            assert block.count('Type: OpenImageDenoise')==passes
            sent=list(map(int,re.findall(r'Number of lights sent to the device: (\d+)',block)))
            tree=[(k,int(n))for k,n in re.findall(r'Use light (tree|distribution) with (\d+) emitters?',block)]
            counts=list(map(int,re.findall(r'Rendered (\d+) samples in [\d.]+ seconds\s*$',block,re.M)))
            assert counts==[s['samples']]*passes,(name,counts,s['samples'])
            targets=[]
            if state['weight']<1:targets.append(1)
            if state['weight']>0:
                levels=state['sources']
                targets.append(2+sum(power>0 and not hidden for power,_,hidden in levels.values()))
            assert sent==targets and tree==[('tree',j)for j in sent],(name,sent,tree,targets)
            if r['mode']=='main':
                assert sent==([1]if f<=69 else [1,11]if f<=115 else [11]if f<=135 else [12]if f<=153 else [14])
                if cfg['profile']=='native':
                    assert s['samples']==(36 if f<=16 else 72 if f<160 else 36 if f<250 else 40)
            rows[name]=dict(group=group,frame=f,clock=F0+f,mode=r['mode'],sha256=r['sha256'],json=sha(side),seconds=r['seconds'],
                source=identity,state=r['state_sha'],after=r['after_sha'],repeat_eval=view==r['after'],gpu=gpu,oidn=True,sent=sent,sampling=tree,samples=counts,
                log=log.name,block=hashlib.sha256(block.encode()).hexdigest())
            costs.setdefault(group,[]).append(r['seconds'])
    for g,c in costs.items():totals[g]=dict(n=len(c),total=sum(c),mean=np.mean(c),median=np.median(c),max=max(c))
    if not partial:
        allpaths={str(p.relative_to(folder))for p in folder.glob('*/*.png') if p.parent.name not in ('qa','decoded')}
        assert allpaths==set(rows),(allpaths-set(rows),set(rows)-allpaths)
        dump(qa/'capture.json',dict(logs={p.name:sha(p)for p in logs},frames=rows,groups=totals,total=sum(u['total']for u in totals.values()),source=identity))
    print('VERIFIED',folder.name,len(rows),list(rows)[-1:],sum(not u['repeat_eval']for u in rows.values()),flush=True)
    return rows
if __name__=='__main__':check(CACHE/sys.argv[1],'partial'in sys.argv)

