"""同じ720p原画で圧縮だけを比較。空間高域は同一画素で測り、回帰係数と分離。"""
from master06 import *
from picture06 import frame,decoded
from pathlib import Path
AREAS=dict(all=(0,0,1280,720),powder=(989,492,1249,678),sky=(436,16,537,99),helmet=(537,164,783,397))
def signal(pic,t):
    a=np.asarray(pic,'f')
    lum=y(pic)
    low=.25*(lum[:-2,1:-1]+lum[2:,1:-1]+lum[1:-1,:-2]+lum[1:-1,2:])
    high=lum[1:-1,1:-1]-low
    u,v=np.ogrid[-1:1:720j,-1:1:1280j]
    field,meta=film(t,1280,720)
    noise=(field-(1-.032*(v*v+.78*u*u)**2))[::-1,:][1:-1,1:-1].astype('f')
    masks={}
    for k,rect in AREAS.items():
        x,y0,r,b=rect
        region=(slice(max(y0-1,0),b-1),slice(max(x-1,0),r-1))
        crop=high[region]
        area=low[region]
        # 同じ原画から作った画素集合を全方式に使う。暗い空は別扱い。
        valid=(abs(crop)<6.)&(area>35.)&(area<227.)
        if k=='sky':valid=(abs(crop)<6.)&(area>1.)&(area<55.)
        masks[k]=(region,valid)
        if k=='helmet'and t>=270:
            red,green,blue=np.moveaxis(a[1:-1,1:-1][region],2,0)
            keep=(red>38)&(red>1.15*green)&(blue<.7*green)&(abs(crop)<9)
            masks['gold']=(region,keep)
    def judge(img):
        lum2=y(img);high2=hp(img)
        result=dict(mean=float(lum2.mean()),bias=float((lum2-lum).mean()),abs_error=float(abs(lum2-lum).mean()),
            hf=float(high2.std()))
        for k,(region,valid)in masks.items():
            g=noise[region][valid];r=high2[region][valid]
            row=dict(count=len(g),region_sd=high2[region].std())
            if len(g)>64:
                row.update(sd=r.std(),component=(g*r).mean()/g.std(),residual=(r-high[region][valid]).std())
            result[k]=row
        return result
    return judge,meta
def movie_probe(take,crf):
    folder=take/'qa/codec';folder.mkdir(exist_ok=True,parents=True)
    target=folder/f'c{crf}.mp4'
    cmd=[*FFMPEG,'-framerate','30','-start_number','1','-i',take/'frames/%04d.png',
         '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=ratio=11520/11520:max=10000',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1',
         '-c:v','libx264','-preset','medium','-crf',str(crf),'-movflags','+faststart',target]
    if crf==40:
        cmd[cmd.index('-crf')+1]='4'
        cmd[-1:-1]=['-x264-params','mbtree=0:ipratio=1.0:pbratio=1.0']
    if crf in [81,82,83,84]:
        cmd[cmd.index('-crf')+1]='8'
        param='mbtree=0:ipratio=0.5:pbratio=1.0:zones=0,4,b=0.65/5,6,b=0.67/7,7,b=0.72/8,8,b=0.78/9,9,b=0.86/10,10,b=0.97/11,11,b=1.15/12,12,b=1.30/13,359,b=1.5874'if crf in [81,83] else 'zones=0,6,b=1.0/7,7,b=1.04/8,8,b=1.12/9,9,b=1.24/10,10,b=1.4/11,11,b=1.58/12,12,b=1.73/13,359,b=2.0'
        if crf==83:param='keyint=450:scenecut=0:'+param
        if crf==84:param=param.replace('13,359,b=2.0','13,13,b=2.0/14,14,b=2.2/15,15,b=2.5/16,359,b=2.8')
        cmd[-1:-1]=['-x264-params',param]
    if not target.exists():subprocess.run(cmd,check=True)
    rows=inspect_stream(target,folder,'c'+str(crf),[1280,720],360)
    stream=[*FFMPEG,'-i',target,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    with subprocess.Popen(stream,stdout=subprocess.PIPE)as p:
        for i,r in enumerate(rows):
            data=p.stdout.read(720*1280*3);assert len(data)==720*1280*3
            orig=frame(take,i+1)
            measure,meta=signal(orig,i+1)
            r.update(field=meta,source=measure(orig),result=measure(Image.frombytes('RGB',(1280,720),data)),rgb=hashlib.sha256(data).hexdigest())
        assert not p.stdout.read(1)
    assert not p.returncode
    dump(folder/f'c{crf}.json',dict(command=list(map(str,cmd)),decode=list(map(str,stream)),sha=sha(target),bytes=target.stat().st_size,rows=rows))
    print('VERIFIED compression',crf,flush=True)
def ref(take):
    rows=[]
    for t in range(-20,1):
        a=frame(LAST5,t+263)
        measure,meta=signal(a,t)
        rows.append(dict(t=t,source=measure(a),result=measure(decoded(LAST5,t+263)),field=meta))
    a=frame(take,0);measure,meta=signal(a,0)
    zero=dict(t=0,source=measure(a),field=meta)
    return rows,zero
def combine(take):
    folder=take/'qa/codec'
    prior,zero=ref(take)
    results={}
    for crf in [8,6,4,40,81,82,83,84]:
        m=read(folder/f'c{crf}.json')
        rows=prior+m['rows']
        arrays={}
        for branch in ['source','result']:
            for k in ['all','powder','sky','helmet','gold']:
                a=np.array([r[branch].get(k,{}).get('component',np.nan)for r in rows])
                arrays[branch+'_'+k]=a
            arrays[branch+'_hf']=np.array([r[branch]['hf']for r in rows])
        a=arrays['source_all'];b=arrays['result_all']
        ratio=b/a
        hf=arrays['result_hf']/arrays['source_hf']
        bias=np.array([r['result']['bias']for r in rows])
        details=dict(hf=hf[21]-hf[20],ratio=ratio[21]-ratio[20],abs_hf=arrays['result_hf'][21]-arrays['result_hf'][20],
            raw_hf=arrays['source_hf'][21]-arrays['source_hf'][20],previous=ratio[20],first=ratio[21],bias=bias[21]-bias[20])
        def block(off,n):
            p=off+20
            return dict(n=n,from_t=off,component=ranges(b[p:p+n]),retained=ranges(ratio[p:p+n]),hf=ranges(hf[p:p+n]),
                    change=ranges(abs(np.diff(ratio[p:p+n]))),flash=ranges(abs(np.diff(bias[p:p+n],2)/2)))
        result=dict(bytes=m['bytes'],boundary=details,previous=block(-20,21),head=block(1,29),all=block(1,360),tail=block(261,100),end=block(324,37))
        for k in ['gold','sky','powder','helmet']:
            x=arrays['source_'+k][-100:];z=arrays['result_'+k][-100:]
            ok=(x>.12)&np.isfinite(z)
            if ok.any():result[k]=dict(valid=int(ok.sum()),source=ranges(x[ok]),decoded=ranges(z[ok]),retained=ranges(z[ok]/x[ok]))
        results[crf]=result
        print('VERIFIED ratios',crf,details,result['tail']['retained'],result['all']['flash'],result.get('gold'),flush=True)
    dump(folder/'comparison.json',dict(regions=AREAS,reference=prior,reference_only=zero,tests=results))
def delivery(take):
    folder=take/'qa/codec'
    mov=read(take/'movie.json')
    c=mov['variant']
    source=read(folder/f'c{c}.json')
    decoded_meta=read(take/'qa/decoded.json')
    assert all(x['rgb']==z['rgb_sha256']and x['md5']==z['md5'] for x,z in zip(source['rows'],decoded_meta))
    p=read(LAST5/'movie.json')
    paths=[LAST5/p['mp4'],take/mov['mp4']]
    recipe=folder/'sources.txt'
    recipe.write_text(''.join("file '"+str(f)+"'\n"for f in paths))
    target=folder/'compatibility.mp4'
    cmd=[*FFMPEG,'-f','concat','-safe','0','-i',recipe,'-map','0:v','-c:v','copy','-movflags','+faststart',target]
    subprocess.run(cmd,check=True)
    out=inspect_stream(target,folder,'compatibility',[1280,720],623)
    assert [r['md5']for r in out]==[r['md5']for r in read(LAST5/'qa/decoded.json')+decoded_meta]
    dump(folder/'copy.json',dict(command=list(map(str,cmd)),sha=sha(target),sources=signature(*paths),rows=out))
    meta=read(folder/'comparison.json')
    t=np.arange(-20,361)
    prior=meta['reference']
    rows=prior+source['rows']
    for title,lo,hi in [('stock_edge',-20,30),('stock_end',261,360)]:
        series0=[]
        for key in ['hf','all','powder','helmet']:
            def channel(phase,line):
                r=line[phase]
                return r[key]if key=='hf'else r[key].get('component',0.)
            series0.append((key,{k:[channel(k,r)for r in rows[lo+20:hi+21]]for k in ['source','result']}))
        for k in ['hf','all']:
            a={}
            for trial in [8,6,4,c]:
                data=prior+read(folder/f'c{trial}.json')['rows']
                def val(row,p):return row[p]['hf']if k=='hf'else row[p][k]['component']
                a['selected'if trial==c else 'crf'+str(trial)]=[val(r,'result')/val(r,'source')for r in data[lo+20:hi+21]]
            series0.append(('ratio '+k,a))
        plot(take/'qa'/(title+'.png'),'同一画素　高域と既知の粒子成分　採用原画・復号と各圧縮比較',np.arange(lo,hi+1),series0,[0,10,16,20,29]if lo<0 else[324,345,360])
    print('VERIFIED copy 623',flush=True)
if __name__=='__main__':
    take=HOME/sys.argv[1]
    for c in sys.argv[2:]:
        if c=='summary':combine(take)
        elif c=='copy':delivery(take)
        else:movie_probe(take,int(c))
