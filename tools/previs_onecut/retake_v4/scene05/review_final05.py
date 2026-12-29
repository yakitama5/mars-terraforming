"""本番の微細反射を同一面、周辺板、旧位置、試写の同一時刻で検査する。"""
from audit_final05 import *
from track_skin05 import sample,project
from gauge05 import summary
from collections import defaultdict
def footage(take):
    qa=take/'qa'; previous=read(PREVIEW/'qa/decoded.json')
    ref=read(PREVIEW/'qa/capture.json')['files']
    rows=[]; moments=[]
    for f in range(1,264):
        path=f'frames/{f:04}.png'
        assert sha(PREVIEW/path)==ref[path]['sha256']
        assert sha(PREVIEW/f'decoded/{f-1:04}.png')==previous[f-1]['png']
        trial=image(PREVIEW,f);out=decoded(PREVIEW,f)
        small=lambda im:im.resize(trial.size,Image.Resampling.LANCZOS)
        full=small(image(take,f)); movie=small(decoded(take,f))
        stats=lambda a,b:pair(a,b)['luma']
        s=dict(f=f,source=stats(full,trial),decoded=stats(movie,out),Y=y(full).mean(),preview=y(trial).mean())
        rows.append(s)
    top=sorted(rows,key=lambda r:r['source']['mae'],reverse=True)[:5]
    peaks=sorted(set([1,16,17,45,84,123,134,143,144,148,149,150,151,152,156,219,229,235,241,246,250,261,263]+[v['f']for v in top]))
    for f in peaks:
        a,b=decoded(PREVIEW,f),small(decoded(take,f))
        moments.extend([(f'Preview 02  f{f}',a),(f'Final 01  f{f}',b),('6x',delta(a,b,6))])
    for j in range(0,len(moments),12):
        sheet(qa/f'trial_{1+j//12}.png','左から試写02、本番縮小、差の6倍　両動画を復号後に比較',moments[j:j+12],3,(560,315))
    plot(qa/'trial.png','試写02と本番の全時刻　同寸で原画と復号をそれぞれ比較',np.arange(1,264),[
       ('Y',dict(hero=[r['Y']for r in rows],test=[r['preview']for r in rows])),
       *[(label,{k:[v[k][label]for v in rows]for k in ('source','decoded')})for label in ('mae','bias','p95')]],
       [16,47,134,144,155,203,235,241,263])
    dump(qa/'trial.json',dict(rows=rows,highest=top,trial=sha(PREVIEW/'movie.json'),means={k:np.mean([r[k]['mae']for r in rows])for k in ('source','decoded')}))
def panels(take):
    qa=take/'qa';points=read(STILL/'witness.json')
    prev=read(PREVIEW/'qa/follow.json')['rows']
    refer=read(qa/'skin_frames.json')
    rows=[];last={}; images=defaultdict(list); wide=[]
    for f in range(142,156):
        p=prev[f-142];assert p['f']==f
        cfg=read(take/f'frames/{f:04}.json')
        assert cfg['camera']['exposure_ev']==p['ev']and {k:r['power']for k,r in cfg['lights'].items()}==p['emission']
        frames=dict(frames=image(take,f),decoded=decoded(take,f))
        snap=dict(f=f,n=f+97,ev=p['ev'],lights=p['count'],power=p['emission'],height=p['height'],regions={})
        for k in (683,709,730,750,775,805,836):
            xyz=np.array([ray['world']for ray in next(r for r in points if r['center']==k)['rays']])
            xyz[:,2]+=p['height']
            data=snap['regions'][k]=dict(preview=p['source']['window'][str(k)]['Y'],old=p['source']['v3'][str(k)]['Y'],fixed=p['fixed'])
            for kind,raw in frames.items():
                key=k,kind
                uv=project(cfg['camera']['camera_world'],xyz,cfg['camera']['lens_mm'],raw.size)
                cx,cy=uv[4]
                box=sample(uv,raw)
                if kind=='frames'and f<=149:assert abs(box.mean()-next(r for r in refer if r['x']==k)['frames'][f-142]['luminance'])<1e-4
                # 中心を小数画素で追跡した長方形。面の曲率を含むため周辺の傾向にのみ使う。
                base=y(raw)
                areas={20:box}
                for n in [40,80]:
                    x0,y0=np.meshgrid(np.arange(n)-n/2+cx,np.arange(n)-n/2+cy)
                    i,j=x0.astype(int),y0.astype(int)
                    u,v=x0-i,y0-j
                    areas[n]=(1-u)*(1-v)*base[j,i]+u*(1-v)*base[j,i+1]+(1-u)*v*base[j+1,i]+u*v*base[j+1,i+1]
                stats={}
                for n,a in areas.items():
                    d=a-last.get((key,n),a)
                    stats[n]=dict(Y=a.mean(),step=d.mean(),sigma=a.std(),mad=abs(d).mean(),p=np.percentile(d,[1,5,50,95,99]).tolist(),darker=(d<-4).mean(),brighter=(d>4).mean())
                    last[(key,n)]=a
                data[kind]=dict(center=uv[4].tolist(),areas=stats)
                if k in (709,805)and 147<=f<=153:
                    left,top=round(cx)-30,round(cy)-24
                    enlarged=raw.crop((left,top,left+60,top+48)).resize((360,288),Image.Resampling.NEAREST)
                    if kind=='frames':
                        a=image(PREVIEW,f).resize((1280,720),Image.Resampling.LANCZOS)
                        images[k].append((f'preview 02  f{f}',a.crop((left,top,left+60,top+48)).resize((360,288),Image.Resampling.NEAREST)))
                    images[k].append((f"{kind} f{f}   {box.mean():.2f}",enlarged))
        rows.append(snap)
        if 146<=f<=153:
            for name,a in frames.items():
                crop=a.crop((602,129,916,289))
                wide.append((f'{name} f{f}',crop.resize((785,400),Image.Resampling.LANCZOS)))
    for k,ims in images.items():
        sheet(qa/f'panel_{k}.png',f'上部外板 x{k}　試写02を本番寸法へ拡大、本番の実画素、本番の復号',ims,3,(360,288))
    sheet(qa/'panel_wide.png','外板と周囲の明暗　左が本番の原画、右が復号',wide,2,(710,362))
    x=np.arange(142,156)
    series=lambda k,n,grp,stat:[z['regions'][k][grp]['areas'][n][stat]for z in rows]
    panels=[]
    for k in [709,750,805]:
        a={tag:[z['regions'][k][tag]for z in rows]for tag in ('old','preview')}
        a.update({tag:series(k,20,tag,'Y')for tag in ('frames','decoded')})
        panels.extend([(f'Y {k}',a),('step Y',{tag+str(n):series(k,n,tag,'step')for tag in ('frames','decoded')for n in (20,40,80)})])
    plot(qa/'panel.png','外板の同じ投影面と周辺40・80pxの明暗　線は点火、判定終端、離床',x,panels,[144,147,151.5])
    summary={tag:{n:{k:max(abs(z)for z in series(k,n,tag,'step')[6:11])for k in [709,750,805]}for n in (20,40,80)}for tag in ('frames','decoded')}
    dump(qa/'panel.json',dict(rows=rows,peak_f148_to_152=summary,source=sha(PREVIEW/'qa/follow.json'),witness=sha(STILL/'witness.json')))
    print('PANELS',summary)
def seam(take):
    qa=take/'qa';data=read(qa/'edge.json')
    records=[]
    for r in data['rows']:
        root=LAST if r['scene']==4 else take
        frm=r['frame']
        a=image(root,frm)
        assert sha(root/f'frames/{frm:04}.png')==r['hash']
        if records:r['raw_pair']=pair(last,a)
        last=a
        records.append(r)
    dump(qa/'raw_seam.json',records)
if __name__=='__main__':
    import gauge05
    gauge05.FIRST=PREVIEW
    gauge05.plot=lambda path,title,*a,**kw:plot(path,title.replace("試写の全","本番の全").replace("点火前後の実外板","試写02・本番01の実外板"),*a,**kw)
    summary(TAKE)
    seam(TAKE)
    footage(TAKE)
    panels(TAKE)
