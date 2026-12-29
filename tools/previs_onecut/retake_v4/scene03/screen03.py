"""試写・本番の連続露光を原画と復号の両方で確認する。"""
import math
from join03 import *
from sheets03 import V3OLD
from retreat03 import tangent
from PIL import ImageDraw

Y=np.array([.2126,.7152,.0722],'f')
def luma(im):return np.asarray(im,'f')@Y

def frames(take):
    qa=take/'qa'
    w,h=read(take/'settings.json')['resolution']
    size=w,h
    old=read(qa/'decoded.json')
    still=read(STILL/'qa/capture.json')
    source={q['f']:q for q in still['records']if q['group']=='frames' and q['f']>0}
    widths=14
    def ystats(a):
        cols=a.shape[1]//widths
        data=a[:,:cols*widths].reshape(10,h//10,widths,cols).mean(axis=(1,3))
        return dict(mean=float(a.mean()),median=float(np.median(a)),black=float((a<1).mean()),clipped=float((a>=250).mean()),
            cells=data.tolist(),sky=float(a[:h//5].mean()),floor=float(a[-h//5:].mean()))
    stats_table=[]
    last={}
    for f in range(1,N+1):
        row=dict(frame=f,G=f+1116)
        still=None
        if f in source:
            assert sha(STILL/f'frames/{f:04}.png')==source[f]['sha256']
            still=luma(image(STILL,f,'frames').resize(size,LANCZOS))
        for layer in ('frames','decoded'):
            pic=image(take,f,layer)
            y=luma(pic)
            r=ystats(y)
            if still is not None:r.update(still_mae=float(abs(y-still).mean()),still_bias=float((y-still).mean()))
            if layer=='frames':before=y
            else:
                assert abs(r['mean']-old[f-1]['mean'])<.001
                r.update(raw_MAE=float(abs(y-before).mean()),raw_bias=float((y-before).mean()))
            if f!=1:
                d=y-last[layer]
                r.update(delta=float(abs(d).mean()),bias=float(d.mean()),
                  increasing=float((d>12).mean()),decreasing=float((d<-12).mean()))
                metric='delta' if layer=='decoded'else 'src_delta'
                assert abs(old[f-1][metric]-r['delta'])<.001
            row[layer]=r
            last[layer]=y
        stats_table.append(row)
    t=np.arange(1,N+1)
    summary={}
    keys=('frames','decoded')
    for layer in keys:
        s=[r[layer]for r in stats_table]
        for i in range(1,N-1):
            current=np.array(s[i]['cells'])
            a=np.array(s[i-1]['cells'])
            b=np.array(s[i+1]['cells'])
            overshoot=np.maximum(0.,np.maximum(current-np.maximum(a,b),np.minimum(a,b)-current))
            s[i]['peak_cell']=float(overshoot.max())
            s[i]['flash_count']=int((overshoot>5).sum())
            s[i]['flash']=float(abs(s[i]['mean']-.5*(s[i-1]['mean']+s[i+1]['mean'])))
            s[i]['isolated']=float(max(0.,abs(s[i]['bias']) if np.sign(s[i]['bias'])!=np.sign(s[i+1]['bias'])else 0.))
        def largest(key,start=1,end=N,absval=True):
            vals=[(abs(r[key])if absval else r[key],f)for f,r in enumerate(s,1) if key in r and start<=f<=end]
            return max(vals)
        delta=np.array([r['still_mae']for r in s if 'still_mae'in r])
        summary[layer]=dict(mean_still=float(delta.mean()),max_still=largest('still_mae'),mean_count=len(delta),
            max_bias=largest('bias'),worst_flash=largest('flash'),worst_local=largest('peak_cell'),max_reversal=largest('isolated'),
            cuts={str(a):{k:largest(k,a,b) for k in ('delta','bias','flash','peak_cell','flash_count')}
                for a,b in [(1,22),(23,84),(85,99),(100,118),(119,125),(126,161),(162,195),(196,240),(241,300)]})
    for n,a,b in [('brightness',1,300),('twilight',1,103),('air',95,200),('waves',190,300)]:
        r=slice(a-1,b)
        panels=[]
        for k,u in [('mean','Y'),('bias','signed'),('delta','abs'),('flash','2nd / 2'),('peak_cell','local'),('sky','top'),('floor','bottom')]:
            panels.append((u,{name:[x[name].get(k,0.)for x in stats_table[r]]for name in keys}))
        plot(qa/(n+'.png'),'輝度時系列　平均・符号差・絶対差・前後平均との差・局所の突出・上下1/5',t[r],panels,
             [3,34,55,62,70,78,85,98,119,124,162,196,240,285])
    summary['decoded'].update(mean_raw=float(np.mean([r['decoded']['raw_MAE']for r in stats_table])),
               mean_bias=float(np.mean([r['decoded']['raw_bias']for r in stats_table])))
    dump(qa/'timing.json',dict(records=stats_table,summary=summary))
    print('TIMING',summary['decoded']['mean_raw'],summary['frames']['max_still'],summary['decoded']['worst_flash'])

def zone(take,f,layer):
    w,h=read(take/'settings.json')['resolution']
    scale=np.array([w/1280,h/720])
    a=image(take,f,layer)
    y=luma(a)
    src=read(take/f'frames/{f:04}.json')
    limits,vertical=tangent(src)
    ctr=vertical.mean()*scale[1]
    ix=limits*scale[0]
    mid=round(ctr)
    line=y[mid-4:mid+4].mean(axis=0)
    ends=[]
    for side,k in zip(ix,[1,-1]):
        left=round(side)-4
        d=np.maximum(np.diff(line[left:left+9])*k-10,0)
        if not d.any():raise AssertionError((f,layer,k))
        ends.append(float(np.average(left+1+np.arange(len(d)),weights=d)))
    top=T[f]['horizon_y']*scale[1]
    start=math.floor(top)
    band=y[start:start+7]
    profile=np.column_stack((band[:,:w//4],band[:,-w//4:])).mean(axis=1)
    d=np.maximum(-np.diff(profile)-.18,0)
    measured=float(np.average(start+1+np.arange(len(d)),weights=d))if d.any()else None
    return dict(f=f,width=ends[1]-ends[0],horizon=measured,expected=float(ix[1]-ix[0]),
        infinite=top,points=ends,min_contrast=float(d.max()),profile=profile.tolist())

def measure_reflection(rows):
    # v3/tide_match.measure と同じ画面領域と輝度。試写解像度での実画素を使う。
    n,h,w=rows.shape
    x=(np.arange(w)+.5)/w
    y=(np.arange(h)+.5)/h
    water=rows[:,(y>.642)&(y<.917)]
    radial=abs(x-.5)
    centre=water[:,:,radial<.108]
    sides=water[:,:,(radial>.17)&(radial<.365)]
    intensity=np.maximum(water-100.,0.)*(radial<.245)
    total=intensity.sum(axis=(1,2))
    assert np.all(total>0.)
    return dict(path_Y=centre.mean(axis=(1,2)),flanks_Y=sides.mean(axis=(1,2)),
          path_highlight=(centre>120.).mean(axis=(1,2)),path_moment=total/(w*h),
          peak_x=(intensity*x).sum(axis=(1,2))/total,clip=(centre>=250.).mean(axis=(1,2)))

def end_motion(take):
    qa=take/'qa'
    t=np.arange(285,N+1)
    payload={}
    profiles={}
    moon={f:T[f]['moon_px'][0]/1280 for f in range(1,N+1)}
    for layer in ('frames','decoded'):
        rows=[zone(take,int(f),layer)for f in t]
        stats={}
        for k in ('width','horizon','expected','infinite'):
            a=np.asarray([r[k]for r in rows],float)
            finite=np.isfinite(a)
            slope=float(np.polyfit(t[finite]/30,a[finite],1)[0])
            change=np.diff(a)
            stats[k]=dict(start=a[0],end=a[-1],slope=slope,nondecreasing=int((change>=0.).sum()),
                          valid=int(finite.sum()),min_change=float(np.nanmin(change)),max_change=float(np.nanmax(change)))
            assert finite.sum()>=13
            assert slope<(-12 if k in ('horizon','infinite')else -7)
            profiles[layer+' '+k]=a
        payload[layer]=dict(rows=rows,stats=stats)
        paths={}
        for f in range(196,N+1):
            ob=read(take/f'frames/{f:04}.json')
            assert ob['sea']['minimum']>0
            paths[f]=ob['sea']
        payload[layer]['sea']=paths
        images=[luma(image(take,int(f),layer))for f in t[1:]]
        result=measure_reflection(np.stack(images))
        payload[layer]['reflection']={k:np.asarray(v).tolist()for k,v in result.items()}
        offset=np.array(result['peak_x'])-[moon[f]for f in t[1:]]
        payload[layer]['offset']=offset.tolist()
        assert abs(offset.mean())<.04
        print('PULL',layer,stats['width'],stats['horizon'],offset.mean())
    plot(qa/'pull.png','終端の引き　月の水平断面、画面左右の海の端、変化率。実画素で測定',t,[
        (unit,{layer:func(profiles[layer+' '+k]) for layer in ['frames','decoded']})for k,unit,func in [
            ('width','px',lambda a:a),('horizon','px',lambda a:a),('width','px/s',lambda a:30*np.gradient(a)),('horizon','px/s',lambda a:30*np.gradient(a))]])
    plot(qa/'reflection.png','月の反射光と両脇の海　終端15枚',t[1:],[(u,{layer:p['reflection'][k]for layer,p in payload.items()})for k,u in [
         ('path_Y','center'),('flanks_Y','flanks'),('peak_x','center x'),('clip','>=250'),('path_highlight','>120')]])
    dump(qa/'pull.json',payload)

def contact(take):
    qa=take/'qa'
    sheets=qa/'sheets'
    sheets.mkdir(exist_ok=True)
    for group in ('frames','decoded'):
        for start in range(1,N+1,20):
            items=[(f'F{f:03}   G{f+1116}  {(f-1)/30:.3f}s',image(take,f,group))for f in range(start,start+20)]
            tile(sheets/f'{group}_{start:03}.png','試写全コマ　'+group+'　左から右、上から下',items,4,384,216)
    w,h=read(take/'settings.json')['resolution']
    scale=np.array([w/1280,h/720])
    for i in range(3):
        a=[]
        for f,g in [[(3,3),(34,38),(55,55)],[(85,95),(98,119),(124,206)],[(196,255),(240,335),(300,420)]][i]:
            a.append((f'v3  F{g}',Image.open(V3OLD/f'{g:04}.png')))
            a.append((f'v4  F{f}   720p still',image(STILL,f,'frames')))
            a.append((f'v4  F{f}   decoded',image(take,f,'decoded')))
        tile(qa/f'compare_{i+1}.png','v3の近い構図、静止原画、試写復号　時刻は構図で対応',a,3,624,351)
    loops=[('spear',range(-14,16),136,74,4),('hunt',range(-14,16),320,176,2),
        ('actors',range(1,23),222,120,2),('ground',range(92,104),1280,120,1),
        ('peak',range(116,133),540,540,1),('cloud',range(119,131),270,186,2),
        ('ocean',range(191,204),1280,110,1),('last',range(285,301),470,634,1),
        ('glitter',range(286,301),604,266,2),('dusk',[22,34,45,55,62,70,78,82,85],920,480,1)]
    for name,ordered,sw,sh,scaleup in loops:
        columns=1 if name in ('ground','ocean') else 2 if name in ('glitter','dusk') else 3
        cells=columns*(8 if columns==1 else 4)
        for i in range(0,len(ordered),cells):
            arr=[]
            for f in ordered[i:i+cells]:
                cam=T[f]
                if name=='spear':p=np.mean([cam['cast']['B'][k]for k in ('tip','butt')],axis=0)
                elif name=='hunt':p=np.add(cam['cast']['prey']['tripo::Spine_4'],[-30,35])
                elif name=='actors':p=np.add(cam['cast']['B']['head'],[35,5])
                elif name=='ground' or name=='ocean':p=[640,720]
                elif name=='peak':p=cam['moon_px']
                elif name=='cloud':p=np.add(cam['moon_px'],[150,148])
                elif name=='last':p=[640,378]
                elif name=='glitter':p=[640,555]
                else:p=[490,505]
                im=image(take,f,'decoded')if f>0 else image(previous(take),756+f,'decoded')
                x,y=np.round([sw,sh]*scale).astype(int)
                arr.append((f'G{1116+f}   F{f:+04}',crop(im,p*scale,int(x),int(y))))
            tile(qa/f'{name}_{i//cells+1}.png',f'復号  {name}   {scaleup}倍　F0は直前の試写末尾',arr,columns,int(x*scaleup),int(y*scaleup))

if __name__=='__main__':
    target=CACHE/sys.argv[1]
    frames(target)
    end_motion(target)
    contact(target)
