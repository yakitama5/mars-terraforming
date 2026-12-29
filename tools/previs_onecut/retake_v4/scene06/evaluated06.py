"""試写・本番寸法で演技の移動と遮蔽、撮影した座標と復号の色を照合する。"""
from picture06 import *
import shutil
def view(take):
    qa=take/'qa'
    w,h=dims(take)
    source=HOME/f'sky{h}'
    assert sha(source/'track.json')==sha(take/'track.json')and sha(source/'handles.json')==sha(take/'handles.json')
    sky=read(source/'visibility.json')
    t=np.array([r['t']for r in sky])
    fraction=np.array([r['visible']/r['rays']for r in sky])
    report=dict(first=t[fraction>0].min(),clear=t[fraction==1].min(),falls=(np.diff(fraction)<0).sum(),
          minimum=min(r['edge_px']for r in sky if 121<=r['t']<=190),first_full_helmet=min(r['t']for r in sky if r['boxes']['helmet'][0][1]>=0. and r['t']>=120))
    earlier={r['t']:r for r in read(HOME/'sky05/visibility.json')}
    report['maximum_ray_difference']=max(abs(r['visible']-earlier[r['t']]['visible'])for r in sky if r['t']in earlier)
    assert report['falls']==0 and fraction[-1]==1
    records=[];entries=[]
    for r in sky:
        j=int(r['t'])
        if j<160 or j!=r['t']:continue
        cx,cy=r['center'];(x0,y0),(x1,y1)=r['bounds']
        x,y0b=int(round(cx)),int(round(cy))
        rec=dict(t=j,cx=cx,cy=cy,visible=r['visible'],rays=r['rays'])
        for key,method in [('original',frame),('decoded',decoded)]:
            a=method(take,j)
            crop=a.crop((x-60,y0b-48,x+60,y0b+48))
            if j in [166,169,170,171,173,175,179,181,185,189,193,195,196,201,212,236,256,276,288,300,316,324,345,360]and key=='decoded':
                entries.append((f't{j}   {r["visible"]}/{r["rays"]}',crop))
            v,u=np.mgrid[y0b-48:y0b+48,x-60:x+60]
            inside=((v-cy)/((y1-y0)*.51))**2+((u-cx)/((x1-x0)*.51))**2<=1.
            rgb=np.asarray(crop,int)[inside]
            rec[key]=dict(blue=int(((rgb[:,2]-rgb[:,0]>12)&(rgb[:,2]>45)).sum()),n=len(rgb),mean=rgb.mean(0).tolist())
        records.append(rec)
    pages(qa,'earth','地球の位置を追跡　表示順の復号・可視レイ数',entries,6,4,(284,227))
    dump(qa/'planet.json',dict(**report,rows=records))
    print('VERIFIED earth',report,flush=True)
    x=[r['t']for r in records]
    plot(qa/'planet.png','地球の幾何可視率と青の画素率　後退から下辺の寄りまで',x,[
        ('ratio',dict(geometric=[r['visible']/r['rays']for r in records],**{k:[r[k]['blue']/r[k]['n']for r in records]for k in ('original','decoded')})),
        ('px',{k:[r[k]for r in records]for k in ('cx','cy')})],[169,196,212,276,345])
def contact(take):
    qa=take/'qa';w,h=dims(take)
    refs=qa/'motion'
    refs.mkdir(exist_ok=True)
    for name in ['press','weight','support','radio','open','grains','arc0','arc1','travel']:
        p=MOTION/f'qa/{name}.png'
        shutil.copyfile(p,refs/p.name)
        assert sha(p)==sha(refs/p.name)
    _,data,cam=timeline(MOTION)
    fixed=read(MOTION/'fixed.json')[str(h)]
    press=read(MOTION/'qa/press.json')
    body=read(MOTION/'qa/core.json')
    captured=read(qa/'lineage.json')
    for r in captured:
        assert r['geometry']==data[r['t']]['geometry']
    records=[]
    for t in np.arange(82,229.01,.125):
        s=data[t];r=dict(t=t,root=s['pixel']['root'],shaft=s['shaft'],seat=s.get('seat',{}),dust=captured[int(t)]['dust']if t==int(t)else None)
        for side in ['Left','Right']:
            a=s[side]
            r[side]=dict(pixel={k:(np.array(s['pixel'][side+k])*[w/1280,h/720]).tolist()for k in ['Hand','Arm','Leg','ForeArm']},
                 height=a['wrist'][2],angle=a['angles'],gaps={k:m['gap_mm']for k,m in a['support'].items()})
        r['root']=(np.array(r['root'])*[w/1280,h/720]).tolist()
        records.append(r)
    x=[r['t']for r in records];mark=[94,121,124,143,153,169,188,208,219]
    side=lambda key:{s:[r[s]['pixel'][key][1]for r in records]for s in ['Left','Right']}
    plot(qa/'actors.png','本画の寸法で再投影　押し込み・離手・操作',x,[
        ('hand y',side('Hand')),('elbow y',side('ForeArm')),('shoulder y',side('Arm')),('knee y',side('Leg')),
        ('root y',dict(post=[r['root'][1]for r in records])),('m',dict(tip=[r['shaft'][2] for r in records])),
        ('mm',{s:[min(20.,min(r[s]['gaps'].values()))for r in records] for s in ['Left','Right']})],mark)
    reduced={s:{k:(np.array(press[s][k])*[w/1280,h/720]).tolist()for k in ['total','isolated','camera_only']}for s in ['Left','Right']}
    dump(qa/'contact.json',dict(motion=sha(MOTION/'data.json'),timeline=sha(qa/'lineage.json'),core=body,fixed=fixed,
         pressure=reduced,tip=read(MOTION/'contact.json'),cloth=sha(HOME/'folds10/fold.json'),rows=records))
    print('VERIFIED gestures',reduced,flush=True)
if __name__=='__main__':
    folder=HOME/sys.argv[1];view(folder);contact(folder)
