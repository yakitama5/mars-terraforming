"""表示順全コマの検査。拡大は復号済みの実画素のみを使い、原画と独立に比較。"""
from join06 import *
from rushes06 import REPEAT,CONTROLS
from grade06 import comparison
def frame(take,t):return image(take,t,'frames')
def decoded(take,t):return image(take,t-1,'decoded')
def bounds(take,rect):
    w,h=dims(take)
    return tuple(round(v*r)for v,r in zip(rect,(w/1280,h/720,w/1280,h/720)))
def grid(take):
    qa=take/'qa'
    size=dims(take)
    rec=read(qa/'decoded.json')
    sources=read(qa/'lineage.json')
    display=[];approved=[];track=[]
    items=[]
    inspected=[1,9,10,14,16,20,21,28,29,30,45,72,82,92,94,96,98,101,103,108,113,121,124,130,136,143,153,160,166,173,181,188,196,207,208,212,219,220,229,240,276,288,324,345,358,360]
    values=[]
    for t in range(1,361):
        a=frame(take,t);b=decoded(take,t)
        raw=y(a);compressed=y(b)
        r=rec[t-1]
        assert a.size==b.size==size and r['frame']==t and r['decoded']==t-1
        assert sources[t]['source']==r['source']and r['rgb_sha256']==hashlib.sha256(b.tobytes()).hexdigest()
        assert abs(raw.mean()-r['src_mean'])<.00001 and abs(compressed.mean()-r['mean'])<.00001
        stats=pair(a,b)
        assert abs(stats['luma']['mae']-r['mae'])<1.e-5
        def readout(Y):
            return dict(min=Y.min(),max=Y.max(),Y=Y.mean(),sigma=Y.std(),white=float((Y>251).mean()),black=float((Y<4).mean()))
        line=dict(t=t,G=G0+t,original=readout(raw),decoded=readout(compressed),delta=stats,gop=r['kind'],key=r['key'])
        if values:
            for k,v,w in zip(('original','decoded'),values[-1],[raw,compressed]):
                d=w-v
                line[k].update(change=abs(d).mean(),bias=d.mean(),p95=np.percentile(abs(d),95))
        if len(values)==2:
            for k,l,c,u in zip(('original','decoded'),values[-2],values[-1],[raw,compressed]):
                z=c-(l+u)*.5
                display[-1][k].update(flash=z.mean(),energy=np.abs(z).mean(),
                    high=np.logical_and(c-l>8,c-u>8).mean(),low=np.logical_and(l-c>8,u-c>8).mean())
        values=(values+[(raw,compressed)])[-2:]
        display.append(line)
        if t in PRIMARY:
            ref=image(STILL,t).resize(size,Image.Resampling.LANCZOS)
            approved.append(dict(t=t,hash=sha(STILL/f'main/{t:04}.png'),source=pair(a,ref),decoded=pair(b,ref)))
            if t in inspected:
                track.extend([(f't{t}  approved',ref),('source',a),('decoded',b)])
                if len(track)==12 or t==360:
                    sheet(qa/f'approved_{t:03}.png','同じ時刻　承認時の原画・今回の原画・復号',track,3,(511,287))
                    track=[]
        items.append((f't{t:03}  G{G0+t}  '+r['kind'],b))
        if len(items)==20:
            sheet(qa/f'all_{t//20:02}.png','全枚の復号　表示順　時刻とフレーム種別',items,4,(420,236))
            items=[]
    dump(qa/'display.json',display);dump(qa/'approved.json',approved)
    keys=[v['t']for v in display if v['key']]
    gop={k:dict(n=sum(r['kind']==k for r in rec),mae=ranges(np.array([r['mae']for r in rec if r['kind']==k])))for k in sorted({r['kind'] for r in rec})}
    metric=lambda k:{j:np.array([v[j].get(k,0.)for v in display])for j in ('original','decoded')}
    extrema=set()
    for k in ('flash','energy','low','high','change'):
        for a in metric(k).values():extrema.add(int(abs(a).argmax())+1)
    for t in sorted(extrema|set(keys)|{max(rec,key=lambda z:z['mae'])['frame']}):
        entries=[]
        for f in range(max(1,t-2),min(360,t+2)+1):
            a,b=frame(take,f),decoded(take,f)
            entries.extend([(f't{f}   source',a),('decoded',b),('8x error',diff(a,b))])
        sheet(qa/f'peak_{t:03}.png','キーと大きな変化の前後　右は復号絶対差の8倍',entries,3,(466,262))
    dump(qa/'peaks.json',dict(keys=keys,extrema=sorted(extrema),gop=gop,approved=len(approved),avg=np.mean([v['decoded']['luma']['mae']for v in approved])))
    plot(qa/'display.png','表示順　変化量・前後からの明滅と圧縮の影響',np.arange(1,361),[
      ('Y',metric('Y')),('step',metric('change')),('signed',metric('bias')),('pulse',metric('flash')),
      ('abs pulse',metric('energy')),('area',dict(high=metric('high')['decoded'],low=metric('low')['decoded'])),
      ('white',metric('white')),('MAE',dict(compression=[v['delta']['luma']['mae']for v in display]))],[10,20,29,94,106,121,143,169,188,208,219,276,324])
    print('VERIFIED picture',len(display),keys,extrema,len(approved),flush=True)
def detail(take):
    qa=take/'qa'
    for label,title,frames0,rect,sz,n,m in [
      ('shadow','影と握り　静止した地表を同じ位置で読む',[29,36,45,54,60,69,74,82,85,88,91,93],(511,0,1131,260),(747,313),2,6),
      ('impact','先端と影・最初の扇　接触は94の露光内',range(87,108),(130,50,925,710),(531,441),3,3),
      ('load','体重の移動　両手・屈曲した膝・根元を同一画面で追う',range(119,155),(285,0,946,720),(492,536),3,3),
      ('pressure','手と竿　両方の手が同方向へ沈む',range(121,154),(452,110,858,433),(405,322),4,3),
      ('plume','二度目の扇と沈降　影の中の細粉',range(124,172),(555,516,865,720),(419,276),4,4),
      ('open','先に右手を開く　後から左手が離れる',range(151,193),(440,115,871,561),(435,450),4,3),
      ('reveal','ヘルメット・竿の隙間と地球',range(166,201),(463,0,819,278),(425,332),4,4),
      ('radio','指先と胸の左端の操作部　208〜219で押す',range(193,231),(431,139,797,511),(410,417),4,3),
      ('horizon','姿勢を起こして、旗の側へ向き、通信へ戻る',[221,231,239,248,256,266,276,284,292,304,318,324,336,345,352,358,359,360],None,(782,440),2,3),
      ('visor','金面と装具の反射　実像の地球との位置関係',[136,164,181,196,212,228,241,260,276,284,300,316,324,332,340,345,350,356,359,360],(475,7,842,449),(379,456),4,3)]:
        entries=[(f't{t}  G{G0+t}',decoded(take,t).crop(bounds(take,rect))if rect else decoded(take,t))for t in frames0]
        pages(qa,label,'復号　'+title,entries,n,m,sz)
        if label in ('radio','open','plume'):
            enhanced=[(k,Image.fromarray(np.rint(255*np.sqrt(np.asarray(pic,'f')/255)).astype('uint8')))for k,pic in entries]
            pages(qa,'lift_'+label,'暗部検査のみ　表示RGB平方根　'+title,enhanced,n,m,sz)
    print('VERIFIED closeups',flush=True)
def filmtrace(take):
    qa=take/'qa'
    w,h=dims(take)
    v,u=np.ogrid[-1:1:h*1j,-1:1:w*1j]
    fall=1.-.032*(u*u+.78*v*v)**2
    previous=predecessor(take)
    rows=[];samples=[]
    for t in range(-20,421):
        field,meta=film(t,w,h)
        if t in (-20,420):assert np.array_equal(field,film(t,w,h,'ordinary')[0])
        row=dict(t=t,**meta)
        noise=np.flipud(field-fall)[1:-1,1:-1]
        if rows:row['adjacent']=float((prior*noise).mean()/prior.std()/noise.std())
        prior=noise
        if t<=360:
            folder=previous if t<=0 else take
            index=263+t if t<=0 else t
            sensor=np.ones((h,w,4),'f')
            sensor[:,:,:3]=field[:,:,None]
            sha256=hashlib.sha256(sensor.tobytes()).hexdigest()
            history=read(folder/f'frames/{index:04}.json')
            known=history['film']['grain']if t<=0 else history['optics']['film']['hash']
            assert known==sha256,(t,known,sha256)
            row['hash']=known
            for label,method in [('source',frame),('decoded',decoded)]:
                picture=method(folder,index)
                high=hp(picture)
                low=y(picture)[1:-1,1:-1]-high
                ok=(abs(high)<6)&(low>35)&(low<227)
                roi=high[ok].astype(float)
                g=noise[ok]
                assert len(g)>50,t
                row[label]=dict(count=len(g),correlation=np.corrcoef(roi,g)[0,1],
                    component=(g*roi).mean()/np.mean(g*g)*g.std(),sigma=roi.std())
        rows.append(row)
    assert rows[20]['hash']==read(take/'frames/0000.json')['optics']['film']['hash']
    dump(qa/'film.json',rows)
    plot(qa/'film.png','通し時刻の粒状性　前作からの立上がりと追加分の減衰　360以後は数式のみ',np.arange(-20,421),[
        ('sigma',dict(field=[r['sigma']for r in rows],actual=[r['std']for r in rows])),
        ('corr',dict(spatial=[r['horizontal']for r in rows],temporal=[r.get('adjacent',0.)for r in rows]))],[-20,0,16,324,360,420])
    plot(qa/'film_measured.png','既知の粒子場の回帰成分と相関　実画と復号',np.arange(-20,361),[
        (k,{label:[r[label][k]for r in rows if r['t']<=360]for label in ['source','decoded']})for k in ['component','correlation','sigma']],[-20,0,16,94,143,212,324,360])
    print('VERIFIED film',len(rows),flush=True)
def controls(take):
    qa=take/'qa'
    repeat=[]
    for t in REPEAT:
        a,b=[read(take/f'{mode}/{t:04}.json')for mode in ('frames','reverse')]
        assert all(a[k]==b[k]for k in ['body','camera','optics','identity'])
        repeat.append(dict(t=t,first=a['sha256'],second=b['sha256'],delta=pair(frame(take,t),image(take,t,'reverse'))))
    assert all('VERIFIED RESUME frames '+str(t)in (take/'shoot06.log').read_text()for t in [0,14,82,94,136,212,360])
    dump(qa/'restarted.json',repeat)
    comparison(take,'frames',qa,'reverse',boost=16)
    entries=[];details=[]
    for name,times in CONTROLS.items():
        for t in times:
            if name=='nodust':rect=(116,84,982,720)if t<112 else (539,503,881,720)
            elif t<30:rect=(744,232,1240,526)
            elif t<112:rect=(208,359,762,704)
            elif t<168:rect=(458,425,915,714)
            else:rect=(443,74,856,319)
            box=bounds(take,rect)
            a=frame(take,t).crop(box)
            b=image(take,t,name).crop(box)
            c=decoded(take,t).crop(box)if t else a
            def measure(X,Y):
                x=y(X);y1=y(Y)
                return dict(delta=pair(X,Y),hf=hp(X).std(),area=int(np.sum(abs(x-y1)>6.)))
            probe=y(a)-y(b)
            delta=y(c)-y(b)
            valid=abs(probe)>6.
            record=dict(t=t,name=name,box=box,source=measure(a,b),decoded=measure(c,b)if t else None,compression=measure(c,a)if t else None)
            if valid.sum()>0 and t:
                record['signed_gain']=float(np.sum(probe[valid]*delta[valid])/np.sum(probe[valid]**2))
                record['same_sign']=float((delta[valid]*probe[valid]>0).mean())
            details.append(record)
            entries.extend([(f'{t}  {name}',b),('source',a),('decoded'if t else 'test',c),('8x control',diff(a,b))])
        pages(qa,'compare_'+name,'対照・原画・復号　右は原画と対照の絶対差8倍　'+name,entries,4,4,(428,268))
        entries=[]
    dump(qa/'controls.json',details)
    print('VERIFIED controls',len(details),len(repeat),flush=True)
if __name__=='__main__':
    take=HOME/sys.argv[1]
    grid(take)
    detail(take)
    controls(take)
    filmtrace(take)
