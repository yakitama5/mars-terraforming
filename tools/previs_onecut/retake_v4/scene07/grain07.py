"""煙、月面、金面。短いGOPだけをメモリで試験し、試写や本編を書き出さない。"""
from proof07 import *
import stock06
from stock06 import FFMPEG,signal,film
from gate06 import G0
import subprocess
S5=VAULT/'scene05/final01'
def reset(folder,first):
    n=66-first
    param='keyint=450:scenecut=0:mbtree=0:ipratio=1.0:pbratio=1.0:zones=0,%d,b=1.5874'%(n-1)
    cmd=[*FFMPEG,'-f','image2pipe','-vcodec','png','-framerate','30','-i','-','-frames:v',str(n),
       '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=ratio=11520/11520:max=10000',
       '-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1',
       '-c:v','libx264','-preset','medium','-crf','8','-x264-params',param,'-f','h264','-']
    frames=b''.join((folder/f'main/{i:04}.png').read_bytes()for i in range(first,66))
    stream=subprocess.run(cmd,input=frames,check=True,stdout=subprocess.PIPE).stdout
    decode=[*FFMPEG,'-f','h264','-i','-','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    raw=subprocess.run(decode,check=True,input=stream,stdout=subprocess.PIPE).stdout
    b=720*1280*3
    assert len(raw)==n*b
    records={}
    for i in range(n):
        buf=raw[b*i:b*(i+1)]
        path=folder/f'qa/reset{first}/{first+i:04}.png'
        path.parent.mkdir(exist_ok=True)
        Image.frombytes('RGB',(1280,720),buf).save(path,compress_level=1)
        records[first+i]=dict(rgb=hashlib.sha256(buf).hexdigest(),png=sha(path))
    assert len({p['rgb']for p in records.values()})==n
    return dict(first=first,stop=65,input_sha=hashlib.sha256(frames).hexdigest(),encode=cmd,decode=decode,ffmpeg=sha(Path(cmd[0])),stream=hashlib.sha256(stream).hexdigest(),frames=records)
def score(a,b):
    for k in ['all','sky','powder','helmet','gold']:
        if k in b and 'component'in b[k] and abs(a[k]['component'])>.01:
            b[k]['retention']=float(b[k]['component']/a[k]['component'])
            b[k]['hf_delta']=float(b[k]['region_sd']-a[k]['region_sd'])
def study(folder,proxy=False):
    qa=folder/'qa';origin='frames' if proxy else 'main'
    films={s:reset(folder,s)for s in (0,1)}if not proxy else {}
    dump(qa/'resets.json',films)
    observations=[]
    for i,m,d,frames in [(5,S5,'frames',range(243,264)),(6,PRIOR,'frames',list(range(1,30))+list(range(324,361))),(7,folder,origin,range(66))]:
        for f in frames:
            name=f'{f:04}.png'
            meta=read(m/d/f'{f:04}.json')
            g=meta['G'];t=g-G0
            x=get(m,f,d)
            # 同じGでは原画で固定した同一集合を使う。空が隠れた後は評価不能。
            roi=dict(all=(0,0,1280,720))
            if t>=324:
                q=t-360
                roi['helmet']=(537,164,783,397)if q<=8 else (432,210,880,480)if q<=35 else (318,122,966,566)
                if q<=16:roi['sky']=(436,16,537,74)
                elif q<=35:roi['sky']=(405,16,495,62)
                elif q<=46:roi['sky']=(307,10,427,53)
                if q<=5:roi['powder']=(989,492,1249,678)
                elif q<=43:roi['powder']=(54,530,154,631)
                else:roi['powder']=(1159,349,1222,518)
            elif t>=14:roi['powder']=(989,492,1249,678)
            orig=stock06.AREAS
            stock06.AREAS=roi
            try:judge,info=signal(x,t)
            finally:stock06.AREAS=orig
            layer=meta['film']['grain']if i==5 else (meta['optics']if i==6 else meta['state']['sensor'])['film']['hash']
            field,_=film(t,1280,720)
            pixels=np.ones((720,1280,4),'f');pixels[:,:,:3]=field[:,:,None]
            assert hashlib.sha256(pixels.tobytes()).hexdigest()==layer,(i,f)
            info.update(hash=layer,edge_center=1.,edge_corner=1-.032*1.78**2)
            variants={}
            if i<7 or proxy:variants['decoded']=m/'decoded'/f'{f-1:04}.png'
            else:
                variants['reset']=qa/'reset0'/name
                if f>0:variants['decoded']=qa/'reset1'/name
            if i==5:variants['bare']=VAULT/'scene05/still01/clean'/name
            else:variants.update(bare=m/('grainfree'if i==7 else 'bare')/name,ordinary=m/'ordinary'/name)
            row=dict(scene=i,f=f,G=g,film=info,source=judge(x),sha=sha(m/d/name),roi=roi)
            for k,path in variants.items():
                if not path.exists():
                    assert k in ('bare','ordinary'),path
                    continue
                im=Image.open(path).convert('RGB')
                row[k]=result=judge(im);result['sha']=sha(path);score(row['source'],result)
                if k in ('bare','ordinary'):result['difference']=pair20(x,im)
            observations.append(row)
        print('VERIFIED film',i,len(observations),flush=True)
    dump(qa/'film.json',observations)
    controls={r['f']:r for r in observations if r['scene']==7}
    pre=next(r for r in observations if r['G']==2675 and r['scene']==6)
    assert controls[0]['film']==pre['film']
    deltas={}
    for key,f in [('reset',0),('decoded',1)]:
        p=controls[f]
        deltas[f]=dict(retention=p[key]['all']['retention']-pre['decoded']['all']['retention'],
            hf=p[key]['hf']-pre['decoded']['hf'],actual=p['source']['hf']-pre['source']['hf'])
    light=[r for r in observations if not(r['scene']==7 and r['f']==0)]
    for k,selection,title in [('entry',light[:50],'煙から月面'),('exit',light[50:],'月面から金面へ')]:
        a=np.array([r['G']for r in selection]);at=[2315,2331,2639,2675,2735]
        panels=[(key,{key:[r['film'][key]for r in selection]})for key in ['mix','sigma','coefficient','horizontal']]
        panels.extend([('regression',{key:[r[key]['all'].get('component',0)for r in selection]for key in ['source','decoded']}),
            ('HF (code)',{key:[r[key]['hf']for r in selection]for key in ['source','decoded']})])
        if all('retention'in r['decoded']['all']for r in selection):panels.append(('ratio',dict(decoded=[r['decoded']['all']['retention']for r in selection])))
        plot(qa/('film_'+k+'.png'),title+'｜実クロックG、既知粒子の回帰と高域',a,panels,at)
    dump(qa/'film_delta.json',deltas)
    print('Boundary',deltas)
    return observations
if __name__=='__main__':study(CACHE/sys.argv[1])

