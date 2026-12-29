"""480pと720pを別々の画素で測定。強度、相関、原画上のマスクと圧縮誤差を分ける。"""
from ledger07 import *
from grade06 import hp
from grain07 import score
from stream06 import FFMPEG
from PIL import Image
import subprocess
def scaled(rect,size):
    w,h=size
    return tuple(round(q*t)for q,t in zip(rect,[w/1280,h/720]*2))
def rois(t,size):
    areas={'all':(0,0,1280,720)}
    if t>=324:
        f=t-360
        areas['helmet']=(537,164,783,397)if f<=8 else (432,210,880,480)if f<=35 else (318,122,966,566)
        if f<=16:areas['sky']=(436,16,537,74)
        elif f<=35:areas['sky']=(405,16,495,62)
        elif f<=46:areas['sky']=(307,10,427,53)
        if f<=5:areas['powder']=(989,492,1249,678)
        elif f<=43:areas['powder']=(54,530,154,631)
        elif f<=65:areas['powder']=(1159,349,1222,518)
        if f>170:
            areas.pop('helmet')
    elif t>=14:areas['powder']=(989,492,1249,678)
    return {k:scaled(v,size)for k,v in areas.items()}
def signal(pic,t,wide=True):
    w,h=pic.size
    rgb=np.asarray(pic,'f');lum=y(pic)
    high=hp(pic);low=lum[1:-1,1:-1]-high
    u,v=np.ogrid[-1:1:h*1j,-1:1:w*1j]
    layer,meta=film(t,w,h)
    noise=(layer-(1-.032*(v*v+.78*u*u)**2))[::-1,:][1:-1,1:-1].astype('f')
    masks={};bounds=rois(t,(w,h))
    for k,(x,s,right,bottom)in bounds.items():
        if not wide and k!='all':continue
        rect=(slice(max(0,s-1),bottom-1),slice(max(0,x-1),right-1))
        crop=high[rect];area=low[rect]
        mask=(abs(crop)<6)&(area>35)&(area<227)
        if k=='sky':mask=(abs(crop)<6)&(area>1)&(area<55)
        masks[k]=rect,mask
        if k=='helmet':
            r,g,b=np.moveaxis(rgb[1:-1,1:-1][rect],2,0)
            masks['gold']=rect,(r>38)&(r>1.15*g)&(b<.7*g)&(abs(crop)<9)
    def judge(image):
        lum2=y(image);high2=hp(image)
        out=dict(mean=lum2.mean(),bias=(lum2-lum).mean(),abs_error=abs(lum2-lum).mean(),hf=high2.std())
        for k,(region,ok)in masks.items():
            q=noise[region][ok];m=high2[region][ok]
            row=dict(count=len(q),region_sd=high2[region].std())
            if len(q)>64:row.update(sd=m.std(),component=(m*q).mean()/q.std(),residual=(m-high[region][ok]).std())
            out[k]=row
        return out
    return judge,dict(meta,hash=plane_hash(w,h,layer[:,:,None]),roi=bounds,corner=1-.032*1.78**2)
def references(folder):
    six=previous(folder)
    five=VAULT/'scene05'/('preview02'if six==SIX else 'final01')
    return [(5,five,list(range(243,264))),(6,six,[*range(1,30),*range(324,361)]),(7,folder,[*range(66),97,140])]
def measure(folder):
    qa=folder/'qa';w,h=dims(folder);data=[];pictures={}
    for scene,source,ids in references(folder):
        movies=read(source/'movie.json')
        assert sha(source/movies['mp4'])==movies['sha256']and sha(source/'qa/decoded.json')==movies['decode_sha256']
        dec=read(source/'qa/decoded.json')
        for f in ids:
            path=source/f'frames/{f:04}.png'
            raw=get(source,f,'frames')
            meta=read(path.with_suffix('.json'))
            t=meta['G']-2315
            judge,field=signal(raw,t)
            key=meta['film']['grain']if scene==5 else (meta['optics']if scene==6 else meta['state']['sensor'])['film']['hash']
            assert key==field['hash']and sha(path)==meta['sha256']
            row=dict(scene=scene,f=f,G=t+2315,film=field,sha=sha(path),source=judge(raw))
            params={}
            if f:
                decoded=source/f'decoded/{f-1:04}.png'
                assert sha(decoded)==dec[f-1]['png']and sha(path)==dec[f-1]['source']
                params['decoded']=decoded
                row.update(kind=dec[f-1]['kind'],key=dec[f-1]['key'])
            else:params['reset']=qa/'reset0.png'
            if scene!=5:
                for label in ['ordinary','bare']:
                    g='grainfree'if label=='bare'and scene==7 else label
                    test=source/f'{g}/{f:04}.png'
                    if test.exists():params[label]=test
            for label,file in params.items():
                after=Image.open(file).convert('RGB')
                row[label]=result=judge(after);result['sha']=sha(file)
                score(row['source'],result)
                if label=='ordinary'and t>=420:
                    assert read(file.with_suffix('.json'))['state']['sensor']['film']['hash']==key
            data.append(row)
            if scene==5 and f not in (243,250,256,260,262,263):continue
            if scene==6 and f not in (1,5,10,13,14,16,20,29,324,345,358,359,360):continue
            if scene==7 and f not in (0,1,2,3,4,5,8,16,27,35,45,54,58,59,60,61,62,65,97,140):continue
            at='entry'if t<30 else 'joint'if t<=365 else 'exit'
            crop=scaled((458,180,832,398)if t>=324 else (712,330,1086,548),(w,h))
            pairs=pictures.setdefault(at,[])
            for label in (['source','decoded']if at=='entry'else ['bare','ordinary','source','decoded'if f else 'reset']):
                img=path if label=='source'else params.get(label)
                caption=f'G{t+2315} {scene}/{f}   {label}'
                if img:
                    photo=Image.open(img).convert('RGB').crop(crop)
                    m=row[label]
                    caption+=f"   {m['all']['component']:.3f}   {m['hf']:.2f}"
                else:
                    photo=Image.new('RGB',(100,75),(50,45,45));caption+='     N/A'
                pairs.append((caption,photo))
        print('VERIFIED',scene,len(data),flush=True)
    dump(qa/'film.json',data)
    for title,panels in pictures.items():
        for j in range(0,len(panels),16):
            sheet(qa/f'grain_{title}_{j//16+1}.png','同時刻対照｜回帰係数・高域、S7 f0は短GOPのみ。未撮影はN/A',panels[j:j+16],4,(468,273))
    rows=[r for r in data if r['f']and (r['scene']!=7 or r['f']<=65)]
    for name,seq in [('entry',rows[:50]),('exit',rows[50:])]:
        panels=[(key,{key:[p['film'][key]for p in seq]})for key in ['mix','sigma','coefficient','horizontal']]
        for label in ['component','hf','retention']:
            variants=['decoded']if label=='retention'else ['source','decoded']
            panels.append((label,{k:[(r[k]if label=='hf'else r[k]['all']).get(label,float('nan'))for r in seq]for k in variants}))
        plot(qa/f'film_{name}.png','実クロック G｜記録調の粒子強度・相関、原画と復号',np.array([p['G']for p in seq]),panels,[2315,2331,2639,2675,2735])
    x={(v['scene'],v['f']):v for v in data}
    diff={}
    for key,a,b in [('56',(5,263),(6,1)),('same',(6,360),(7,0)),('67',(6,360),(7,1)),('next',(7,1),(7,2)),('normal',(7,59),(7,60))]:
        p,q=x[a],x[b];prior=p['decoded'];nxt=q['decoded'if b[1]else 'reset']
        diff[key]=dict(raw=q['source']['hf']-p['source']['hf'],hf=nxt['hf']-prior['hf'],retention=nxt['all']['retention']-prior['all']['retention'])
    ratios=np.array([x[7,f]['decoded']['all']['retention']for f in range(1,66)])
    diff['series']=dict(mean=ratios.mean(),min=ratios.min(),max=ratios.max(),maximum=abs(np.diff(ratios)).max(),at=int(abs(np.diff(ratios)).argmax()+2))
    dump(qa/'film_delta.json',diff);print(diff)
if __name__=='__main__':measure(CACHE/sys.argv[1])
