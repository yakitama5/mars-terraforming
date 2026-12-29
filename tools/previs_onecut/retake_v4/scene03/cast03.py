"""露光内の槍先と握り、地表の明滅と稜線、前景の読みやすさ。"""
from screen03 import *

def tracks(take):
    qa=take/'qa'
    w,h=read(take/'settings.json')['resolution']
    scale=np.array([w/1280,h/720])
    p=previous(take)
    raw={q['f']:q for q in read(BANK/'contacts.json')['rows']}
    rows=[]
    actors=[]
    snapshots=[]
    for f in range(-14,86):
        root,g=(p,756+f) if f<=0 else (take,f)
        cam=T[f]
        observe=lambda v,t:np.array(T[t]['cast']['B'][v])*scale
        cast=cam['cast']
        x1,x2=[observe(k,f)for k in ('tip','butt')]
        def distance(k):return float(vector(observe(k,f+.25)-observe(k,f-.25)))
        shoulder=np.add(cast['prey']['tripo::Spine_4'],[-23,17])*scale
        Bhead=np.array(cast['B']['head'])*scale
        matrix=np.array(cam['camera_world'])
        point=(np.array(raw[f]['crew'][1]['hand'])-matrix[:3,3])@matrix[:3,:3]
        hand=scale*([640,360]+np.array([1,-1])*(1280/36*cam['lens_mm'])*point[:2]/-point[2])
        r=dict(f=f,G=1116+f,tip=x1.tolist(),butt=x2.tolist(),length=float(vector(x2-x1)),
               tip_sweep=distance('tip'),butt_sweep=distance('butt'),gap_m=raw[f]['clearance_m'],
               B_hand=hand.tolist(),B_held=raw[f]['crew'][1]['held'],B_to_grip_px=float(vector(hand-(x1+x2)*.5)),
               prey=shoulder.tolist(),prey_head=cast['prey']['tripo::Head_1'])
        assert not r['B_held']
        for source in ('frames','decoded'):
            im=image(root,g,source)
            y=luma(im)
            upper=int(w*.47)
            area=y[:,int(w*.11):upper]
            q=dict(left_hot_row=int((area>225).sum(axis=1).max()),left_peak=float(area.max()))
            if 0<=shoulder[1]<h:
                body=luma(crop(im,shoulder,round(46*scale[0]),round(30*scale[1])))
                q['body']=np.quantile(body,[.01,.1,.5,.9,.99]).tolist()
                q['body_black']=float((body<1).mean())
            if f<=22:q['shaft']=preview_checks.line_contrast(im,x2,x1)
            r[source]=q
        rows.append(r)
        if f in [1,2,3,4,5,6,7,8,9,10,15,22]:
            for source in ['frames','decoded']:
                im=image(root,g,source)
                patch=crop(im,(x1+x2)*.5,round(w*.105),round(h*.094))
                snapshots.append((f'F{f}   {source}',patch))
                cropB=crop(im,hand,round(w*.095),round(h*.10))
                actors.append((f'F{f}   {source}',cropB))
    for k,items,label in [('tip',snapshots,'穂先と草'),('release',actors,'Bの右手')]:
        tile(qa/f'{k}_detail.png',label+'　原画・復号の組　4倍',items,4,items[0][1].width*4,items[0][1].height*4)
    dump(qa/'cast.json',dict(rows=rows,contact=read(BANK/'impact_scan.json')['ground_f']))
    a=rows[:37]
    t=np.array([q['f']for q in a])
    plot(qa/'spear.png','槍とBの右手　実撮影の露光と投影　草・背景もコントラストに含む',t,[
        ('m',{'tip':np.array([r['gap_m']for r in a])}),
        ('px',{k:[r[k]for r in a]for k in ['length','B_to_grip_px']}),
        ('px/MB',{k:[r[k]for r in a]for k in ['tip_sweep','butt_sweep']}),
        ('Y',{k:[r[k]['shaft']['median']for r in a]for k in ['frames','decoded']}),
        ('fraction',{k:[r[k]['shaft']['below5']for r in a]for k in ['frames','decoded']})],[0,2.865591,5,10,15])
    a=[r for r in rows if 'body'in r['decoded']]
    plot(qa/'coat.png','マンモスの胴近傍と画面左の高輝度　顔料と背景の両方を含む',[q['f']for q in a],[
        (k,{j:[r[j]['body'][i]for r in a]for j in ('frames','decoded')})for k,i in [('p10',1),('p50',2),('p90',3)]]+
        [('Y<1',{j:[r[j]['body_black']for r in a]for j in ('frames','decoded')}),
         ('Y>225',{j:[r[j]['left_hot_row']for r in a]for j in ('frames','decoded')})],[0,3,34,55,70,78])
    print('CAST',[(q['f'],round(q['decoded']['shaft']['median'],2))for q in rows if q['f']in [0,1,2,3,4,5,10,15,22]],flush=True)

if __name__=='__main__':tracks(CACHE/sys.argv[1])
