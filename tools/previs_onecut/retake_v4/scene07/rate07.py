"""S6試写終端からの粒状感を保ち、全長に対して一つの符号化処方を選ぶ。"""
from stock07 import *
from fractions import Fraction
from stream06 import movie
def slope(ip=.5,pb=.94387,first=1.,last=2.,duration=24,stop=559):
    values=[]
    for j in range(duration):
        u=j/duration
        z=first*(last/first)**(u*u*(3.-2.*u))
        values.append(f'{j},{j},b={z:.6f}')
    values.append(f'{duration},{stop},b={last}')
    return f'keyint=450:scenecut=0:mbtree=0:ipratio={ip}:pbratio={pb}:zones='+('/'.join(values))
def presets():
    return dict(default=None,steady='keyint=450:scenecut=0:mbtree=0:ipratio=1.0:pbratio=0.94387:zones=0,0,b=1.68179/1,559,b=2.0',
                dim=slope(.45,.94387,.75),calm=slope(.5,.94387,.85),early=slope(.55,.94387,.9),
                mid=slope(.6,.94387,.95),bright=slope(.65,.94387,1.),wide=slope(.7,.94387,1.05))
def trials():
    plans={}
    for n,start in enumerate([.838,.860,.88,.9]):
        plans['soft'+str(n)]=slope(.46,.94,start,2.,52)
        plans['plain'+str(n)]=slope(.46,1.,start,2.,52)+':bframes=0'
    return plans
def recover():
    tests={}
    for i,(first,second,third,start)in enumerate([(1.020,.945,.89,.86),(1.005,.925,.91,.87),(1.035,.927,.9,.88),(1.038,.96,.925,.89)]):
        for n,duration in enumerate([48,80]):
            recipe=slope(.46,1.,start,2.,duration)
            a,b=recipe.split('zones=')
            variants=b.split('/')
            for f,val in enumerate((first,second,third),1):variants[f]=f'{f},{f},b={val}'
            tests[f'rise{i}{n}']=a+'zones='+'/'.join(variants)+':bframes=0'
    return tests
def candidates():
    return dict(**presets(),**trials(),**recover())
def chain(folder,recipe,short=False):
    w,h=dims(folder)
    inputs=['-f','image2pipe','-vcodec','png','-framerate','30','-i','-']if short else ['-framerate','30','-start_number','1','-i',str(folder/'frames/%04d.png')]
    out=['-f','h264','-']if short else ['-movflags','+faststart',str(folder/'pending.mp4')]
    return [*FFMPEG,*inputs,'-vf',f'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=ratio={16*h}/{9*w}:max=10000',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-c:v','libx264','-preset','medium','-crf','8',
        *([]if recipe is None else ['-x264-params',recipe]),*out]
def comparison(folder,first,options,dest):
    qa=folder/'qa';w,h=dims(folder);pre=previous(folder)
    judge,_=signal(get(pre,360,'frames'),360)
    a=judge(get(pre,360,'frames'));b=judge(get(pre,360,'decoded'));score(a,b)
    prior=b['all']['retention']
    print('PRIOR',prior,flush=True)
    source=b''.join((folder/f'frames/{j:04}.png').read_bytes()for j in range(first,66))
    data={};size=w*h*3
    decode=[*FFMPEG,'-f','h264','-i','-','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    for k,opt in options.items():
        cmd=chain(folder,opt,True)
        stream=subprocess.run(cmd,input=source,capture_output=True,check=True).stdout
        rgb=subprocess.run(decode,input=stream,capture_output=True,check=True).stdout
        assert len(rgb)==size*(66-first)
        records=[]
        for j in range(first,66):
            pic=get(folder,j,'frames')
            judge,_=signal(pic,j+360,False)
            blob=rgb[(j-first)*size:(j-first+1)*size]
            decoded=Image.frombytes('RGB',(w,h),blob)
            if not j:decoded.save(qa/'reset0.png')
            ref=judge(pic);q=judge(decoded);score(ref,q)
            records.append(dict(f=j,r=q['all']['retention'],hf=q['hf'],delta=q['hf']-ref['hf'],sha=hashlib.sha256(blob).hexdigest(),mae=q['abs_error']))
        v=np.array([p['r']for p in records])
        adj=np.diff(v)
        metrics=dict(entry=v[0]-prior,mean=v.mean(),minimum=v.min(),maximum=v.max(),jump=abs(adj).max(),at=int(abs(adj).argmax()+first+1),
                    p95=np.percentile(abs(adj),95),after=v[30:].mean(),mae=np.mean([p['mae']for p in records]))
        data[k]=dict(stream_sha=hashlib.sha256(stream).hexdigest(),bytes=len(stream),command=cmd,stats=metrics,rows=records)
        print(k,[round(float(metrics[p]),5)for p in ('entry','mean','jump','p95','after','mae')],flush=True)
        dump(qa/dest,dict(prior=prior,source=hashlib.sha256(source).hexdigest(),first=first,decode=decode,cases=data))
    panels=[]
    for j in range(0,len(data),4):
        subset=list(data)[j:j+4]
        for key in ('r','delta'):
            panels.append((key,{k:[p[key]for p in data[k]['rows']]for k in subset}))
    plot((qa/dest).with_suffix('.png'),'短区間の符号化比較｜粒子の保持率 r と高域差 delta',np.arange(first,66),panels,[1,16,35,60])
if __name__=='__main__':
    folder=CACHE/sys.argv[1]
    if 'recover'in sys.argv:comparison(folder,1,recover(),'recover.json')
    elif 'trial'in sys.argv:comparison(folder,1,trials(),'trial.json')
    elif len(sys.argv)>2:
        name=sys.argv[2]
        comparison(folder,0,{name:candidates()[name]},'reset.json')
    else:comparison(folder,1,presets(),'gop.json')
