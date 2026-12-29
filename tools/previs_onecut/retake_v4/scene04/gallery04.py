"""静止画ごとの実GPUと原画の照合、固定倍率と追跡倍率を分けた審査シート。"""
from basis04 import *
sys.path[:0]=[str(LOCAL.parent/'scene02')]
from lab import plot,BG,INK,WHITE,JP,FONT,SMALL
from PIL import Image,ImageDraw
import numpy as np
FORMER=BASE/'assets/v2_gallery_models/_pipeline_runs/v3/scene04_720p30_mb_v3'
def name(f):return f'{f:04}' if isinstance(f,int)else f'{f:06.1f}'
def proof(take,job='still04',additional=()):
    path=take/(job+'.log')
    log=path.read_text()
    cfg=read(take/'settings.json')
    for k,v in {**cfg['scripts'],**cfg['inputs']}.items():assert sha(BASE/k)==v,k
    assert not cfg['light_tree']and not cfg['persistent']and cfg['device']=='GPU'and cfg['oidn_gpu']
    assert cfg['blender']=='5.3.1' and cfg['denoise']=='OPENIMAGEDENOISE' and cfg['shutter']==.5
    assert cfg['center']=='CENTER' and cfg['fps']==30 and cfg['view']=='AgX'
    files={}
    for part in log.split('BEGIN_FRAME ')[1:]:
        case,n=part.splitlines()[0].split()
        f=float(n) if '.'in n else int(n)
        token=f'SHOT {case} {n} '
        if token not in part:continue
        section=part.split(token)[0]
        png=take/case/(name(f)+'.png')
        record=png.with_suffix('.json')
        r=read(record)
        if job in ('aperture04','fixed04'):
            assert r['entrance']==sha(take/'entrance.json')
            if job=='fixed04':
                assert r['registration']==sha(take/'registration.json')
            if r['path']=='split':
                for key in ('Path tracing on:','Denoising on:','Type: OpenImageDenoise'):
                    assert section.count(key)==2,(f,key)
        assert r['frame']==f and r['variant']==case and r['settings']==sha(take/'settings.json')
        assert r['sha256']==sha(png)
        assert r['oidn_gpu'] and r['device']=='GPU' and not r['light_tree'] and not r['persistent']
        assert abs(float(part.split(token)[1].split()[0])-r['seconds'])<.00051
        logs={}
        for label in ('Path tracing on:', 'Denoising on:'):
            entries=[line.split('|')[-1].strip()for line in section.splitlines()if label in line]
            assert entries and all('Apple M5 Pro'in l and '(Metal)'in l for l in entries)
            logs[label]=entries
        assert 'Type: OpenImageDenoise' in section
        path_key=str(png.relative_to(take))
        assert path_key not in files
        files[path_key]=dict(frame=f,group=case,seconds=r['seconds'],samples=r['samples'],sha=r['sha256'],
            metadata=sha(record),gpu=logs,oidn=True,subdivision_error_mm=r['mesh_error_mm'])
    raw=list(take.glob('*/*.png'))
    assert set(files)=={str(p.relative_to(take))for p in raw if p.parent.name!='qa'}-set(additional)
    main=[x for x in files.values()if x['group']=='frames']
    assert len({r['sha']for r in main})==len(main)
    output='capture.json' if job=='still04'else 'entry_capture.json'
    dump(take/'qa'/output,dict(files=files,main=len(main),main_seconds=sum(t['seconds']for t in main),
        total=len(files),log=sha(path),config=sha(take/'settings.json')))
    return main
def image(take,f,group='frames'):
    if group=='v3':p=FORMER/(name(f)+'.png')
    elif group=='before':p=PREVIOUS/'frames'/(name(f)+'.png')
    else:
        if group=='decoded':f-=1
        p=take/group/(name(f)+'.png')
    return Image.open(p).convert('RGB')
def sheet(dest,title,entries,cols=2,size=(640,360)):
    w,h=size
    out=Image.new('RGB',((w+8)*cols+8,(h+31)*math.ceil(len(entries)/cols)+56),BG)
    draw=ImageDraw.Draw(out)
    draw.text((14,9),title,font=JP,fill=WHITE)
    for i,(caption,img)in enumerate(entries):
        x,y=8+(w+8)*(i%cols),49+(h+31)*(i//cols)
        draw.rectangle((x,y,x+w,y+h),fill=INK)
        factor=min(w/img.width,h/img.height)
        scaled=img.resize((int(factor*img.width+.5),int(factor*img.height+.5)),Image.Resampling.LANCZOS)
        out.paste(scaled,(x+(w-scaled.width)//2,y+(h-scaled.height)//2))
        draw.text((x+2,y+h+4),caption,font=FONT,fill=WHITE)
    out.save(dest)
def pages(take,label,title,keys,groups=('frames',),cols=2,rows=4,size=(640,360),bounds=None):
    entries=[]
    page=1
    for f in keys:
        for g in groups:
            frame=image(take,f,g)
            if bounds:
                l,t,r,b=bounds(f)if callable(bounds)else bounds
                frame=frame.crop(tuple(round(v)for v in (l,t,r,b)))
            entries.append((g+'  F'+str(f),frame))
        if len(entries)>=rows*cols or f==keys[-1]:
            sheet(take/'qa'/(label+f'_{page:02}.png'),title,entries,cols,size)
            page+=1
            entries=[]
def panels(take,main):
    blocks=[('window','海から窓へ',[0,*range(1,17),18,22,24,26,27,28,29,30,31,34,36,42,49,56,65,72,76]),
          ('thinking','休止から手を伸ばす',[87,100,111,115,121,130,136,145,157,164,168,174,176,179,182,186,191,196,198,205,207,215,230,250]),
          ('writing','作図と離紙',[257,269,270,275,289,293,294,307,308,311,313,316]),
          ('rise','押し出しと起立',[345,381,411,438,450,490,494,495,500,510,511,520,530,545,559,570]),
          ('assembly','朝日と組み上げ',[574,575,585,595,600,610,620,629,630,633,634,635,636])]
    ordered=set()
    for k,title,frames in blocks:
        pages(take,k,title,frames)
        ordered.update(frames)
    assert not ordered-{r['frame']for r in main}
    pages(take,'close','休止と支持交代　本カメラ・固定倍率',blocks[1][2],size=(625,410),bounds=(629,213,1214,597))
    pages(take,'finger','両手の連続検査　同じカメラと露光0.5f',list(range(130,211)),('hands',),cols=3,rows=4,size=(542,305))
    pages(take,'hand','支持・握り・持ち替え　本カメラと斜め前方',[130,136,145,157,164,168,174,176,179,182,186,191,196,198,205,207],('frames','hands'))
    pages(take,'touch','軸を挟む瞬間と中指の支持　手の並進だけ追う',[168,176,179,182,186,191,196,198,207,230],('side','thumb'))
    pages(take,'desk','机の小指側と顎、腕の重なり　別角度',[87,115,130,145],('hands','palms'))
    pages(take,'jaw','示指と中指で支える顎、母指、左の袖　両側',[115,130,136,145],('jaw','rear'))
    pages(take,'cornea','視線の変化と顔への反射',[115,130,145,164,176,196],('eye',))
    pages(take,'point','黒鉛と紙面、作図の両端',[269,270,289,307,307.5,308,311,312.5],('point',))
    pages(take,'compare','旧原板と今回の構図', [1,28,56,87,115,145,168,176,196,207,270,307,345,411,450,510,511,559,585,620,630,636],('v3','frames'))
    groups={}
    for p in take.glob('*/*.json'):
        if not p.with_suffix('.png').exists():continue
        key=p.parent.name
        if key in ('qa','frames','hands','jaw','eye','side','thumb','point','palms','rear'):continue
        groups.setdefault(key,[]).append(read(p)['frame'])
    for k,frames in groups.items():pages(take,'control_'+k,'同時刻対照　収録外',sorted(frames),('frames',k))
    def focus(x,y,w,h):
        l=min(max(0,x-w/2),1280-w)
        t=min(max(0,y-h/2),720-h)
        return l,t,l+w,t+h
    projected={r['f']:r for r in read(HAND/'projected.json')}
    def finger(f):
        r=projected[f]
        a,b=r['R_Index3']['center'],r['R_Thumb3']['center']
        return focus((a[0]+b[0])*.5,(a[1]+b[1])*.5,275,165)
    pages(take,'approach','本編の右手　示指と母指を中心に追跡',[87,100,111,115,121,130,136,145,157,164,168,174,176,179,182,186,191,196,198,205,207,215],size=(550,330),bounds=finger)
    tips={r['frame']:r['projection']for r in read(HAND/'tip.json')['rows']}
    pages(take,'lead','作図　芯と定規を中心に追跡',[269,270,275,289,293,294,307,308,311,313],size=(548,328),bounds=lambda n:focus(*tips[n],219,131))
    still=take/'qa'
    entries=[]
    for f in (87,115,145):
        for label,src in [('first',take.parent/'light01c'),('revised',take)]:
            if not (src/'frames'/(name(f)+'.png')).exists():continue
            entries.append((label+'  F'+str(f),image(src,f).crop((675,221,1175,631))))
    sheet(still/'direction.png','初期姿勢と再配置後　左手の映り方、右手と鉛筆の分離',entries,2,(700,574))
def level(im):
    return np.asarray(im,dtype=float)
def error(a,b):
    d=abs(a-b)
    y=d@np.array([.2126,.7152,.0722])
    return dict(mae=float(d.mean()),p99=float(np.percentile(y,99)),max=float(d.max()),
           y_mae=float(y.mean()),gt10=int(np.count_nonzero(y>10)),
           local=float(y.reshape(18,40,32,40).mean(axis=(1,3)).max()))
def compare(take,main):
    old=level(image(take,300,'before'))
    new=level(image(take,0))
    ref=error(old,new)
    assert ref['mae']<.12
    entries=[('S3 F300',Image.fromarray(old.astype('uint8'))),('S4 F0',Image.fromarray(new.astype('uint8'))),
             ('Absolute difference x12',Image.fromarray(np.clip(abs(new-old)*12,0,255).astype('uint8'))),('S4 F1',image(take,1))]
    sheet(take/'qa'/'equal.png','同時刻G1416の海面、月、雲　差分を12倍表示',entries)
    data={}
    for group in ('bare','furnished','bay','no_bay','with_actor','no_actor','with_tools','with_props','no_tools','no_props','repeat','restart','dark','less_clamp','direct','through','cold','warm','reverse'):
        cases={}
        for entry in sorted((take/group).glob('*.json')):
            f=read(entry)['frame']
            a,b=level(image(take,f)),level(image(take,f,group))
            cases[f]=error(a,b)
        if cases:data[group]=cases
    logs=[]
    for entry in main:
        f=entry['frame']
        r=read(take/'frames'/(name(f)+'.json'))
        pic=level(image(take,f))
        c=pic@np.array([.2126,.7152,.0722])
        log=dict(f=f,mean=float(c.mean()),median=float(np.median(c)),clip=float((pic.max(axis=2)>=254).mean()),
                local_max=float(c.reshape(18,40,32,40).mean(axis=(1,3)).max()))
        if r['framing']:
            x,y=np.rint(np.array(r['framing']['eye_xy'])*[1280,720]).astype(int)
            if 0<=x<1280 and 0<=y<720:
                q=pic[max(0,y-3):y+4,max(0,x-4):x+5]
                log['eye']=[x.item(),y.item(),float(q.max()),float(q.mean())]
            else:
                log['eye_outside']=[x.item(),y.item()]
        logs.append(log)
    dump(take/'qa'/'light.json',dict(same_time=ref,controls=data,frames=sorted(logs,key=lambda x:x['f'])))
    print('same',ref,'controls',data)
if __name__=='__main__':
    take=CACHE/sys.argv[1]
    (take/'qa').mkdir(exist_ok=True)
    mains=proof(take)
    compare(take,mains)
    panels(take,mains)
