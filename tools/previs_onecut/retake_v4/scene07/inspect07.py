"""動く金面の領域、反射時の可視線と光量、実接続と役割別の比較。"""
from proof07 import *
from plan07 import MAIN,KEYS,REFLECT,MACRO
from PIL import ImageStat
MOTION=CACHE/'motion04'
def album(folder,label,title,frames,groups=('main',),w=608,h=342,cols=2,rows=4,crop=None):
    entries=[];page=1
    for f in frames:
        for g in groups:
            im=get(folder,f,g)
            if crop:im=im.crop(tuple(map(round,crop(f)if callable(crop)else crop)))
            k=f+40 if g=='v3'else 360+f if g=='before'else f
            entries.append((f'{g}    {k:04}',im))
        if len(entries)>=rows*cols or f==frames[-1]:
            sheet(folder/'qa'/f'{label}_{page:02}.png',title,entries,cols,(w,h))
            entries=[];page+=1
def compare(folder,first='main'):
    qa=folder/'qa'
    stats={};refs={}
    groups=sorted(d for d in folder.iterdir()if d.is_dir()and d.name not in ('qa','decoded',first))
    for g in groups:
        ids=sorted(int(p.stem)for p in g.glob('*.png')if p.stem.isdigit())
        if not ids:continue
        rows=stats[g.name]={}
        for f in ids:
            if not (folder/f'{first}/{f:04}.png').exists():continue
            a,b=get(folder,f,first),get(folder,f,g.name)
            k=read((folder/first/f'{f:04}.json'));r=read((g/f'{f:04}.json'))
            match=k['state_sha']==r['state_sha']
            delta=[key for key,value in k['state'].items()if value!=r['state'].get(key)]
            rows[f]=dict(same_state=match,changes=delta,**pair20(a,b))
        if g.name in ['full','jump','reverse','repeat','pick','resume']:
            assert all(r['same_state']for r in rows.values()),(g.name,[(f,r['changes'])for f,r in rows.items()if not r['same_state']])
        if rows:print(g.name,len(rows),max((float(r['tile20']['maximum']),f)for f,r in rows.items()),flush=True)
    prior=get(PRIOR,360,'frames');a=get(folder,0,first);b=get(CACHE/'alone01',0)
    refs['standalone']=pair20(b,prior);refs['loaded']=pair20(a,prior);refs['same_time']=pair20(a,b)
    dump(qa/'source_comparison.json',dict(entry=refs,groups=stats))
    images=[('S6 t360',prior),('S7 f0 standalone',b),('S7 f0 loaded',a)]
    for label,im in list(images):
        images.append((label+'   3x',im.crop((515,253,815,421))))
    sheet(qa/'same_time.png','同時刻の物理接続と光学｜G2675',images,3,(590,332))
    return stats
if __name__=='__main__':
    folder=CACHE/sys.argv[1];(folder/'qa').mkdir(exist_ok=True)
    compare(folder)

