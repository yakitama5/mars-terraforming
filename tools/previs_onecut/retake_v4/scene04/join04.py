"""入口・出口を1/8fで再照合。検査専用F0は映像に入れず、実カメラの接線と差分速度を分ける。"""
from project04 import *
from gesture04 import norm,span
import shutil
from lab import AX
# 記録の無い区間に折れ線を延ばさず、前作の末尾と0以前の海面を区別。
def plot(path,title,t,panels,events=None,width=1520):
    t=np.asarray(t)
    x=102+(t-t.min())/(t.max()-t.min())*(width-147)
    im=Image.new('RGB',(width,60+len(panels)*199),BG)
    dr=ImageDraw.Draw(im)
    dr.text((19,12),title,font=JP,fill=WHITE)
    for j,(unit,groups) in enumerate(panels):
        values=np.array(list(groups.values()))
        lo,hi=np.nanmin(values),np.nanmax(values)
        span=max(hi-lo,.0001)
        yy=85+199*j
        dr.rectangle((100,yy,width-45,yy+132),fill=INK)
        for f in events or []:
            if t.min()<=f<=t.max():
                xx=np.interp(f,t,x)
                dr.line((xx,yy,xx,yy+132),fill='#827253')
        dr.text((12,yy-24),unit,font=FONT,fill=WHITE)
        for y,v in enumerate((hi,(hi+lo)*.5,lo)):
            dr.text((12,yy+66*y-7),f'{v:8.3f}',font=FONT,fill=WHITE)
            dr.line((100,yy+66*y,width-45,yy+66*y),fill='#36475b')
        for n,(name,a) in enumerate(groups.items()):
            dr.text((165+n*200,yy-26),name,font=FONT,fill=AX[n])
            pts=np.stack((x,yy+132*(hi-np.asarray(a))/span),axis=1)
            ix=np.flatnonzero(np.isfinite(pts).all(axis=1))
            for part in np.split(ix,np.flatnonzero(np.diff(ix)>1)+1):
                if len(part)>1:dr.line(list(map(tuple,pts[part])),fill=AX[n],width=2)
        for i in np.linspace(0,len(t)-1,10).astype(int):
            dr.text((x[i]-22,yy+136),f'{t[i]:.2f}',font=SMALL,fill=WHITE)
    im.save(path)


RGBY=np.array([.2126,.7152,.0722],'f')
def y(im):
    return np.asarray(im,'f')@RGBY
def stats(a,b):
    x=np.asarray(a,'f')-np.asarray(b,'f')
    d=x@RGBY
    return dict(mae=float(abs(x).mean()),bias=float(d.mean()),y_mae=float(abs(d).mean()),
                p99=float(np.percentile(abs(d),99)),max=float(abs(x).max()))
def clip(root,f,group):
    return image(root,f,group)
def delta_image(a,b,gain):
    return Image.fromarray(np.clip(abs(np.asarray(a,int)-np.asarray(b,int))*gain,0,255).astype('uint8'))
def slopes(state):
    result={}
    for k,c in state['channels'].items():
        middle=c['keys'][2]
        pair={}
        for side in ('left','right'):
            dt,dy=np.subtract(middle[side],middle['co'])
            assert dt and middle[side+'_type']=='FREE'
            slope=dy/dt*30
            assert slope==c[side]
            pair[side]=slope
        assert pair['left']==pair['right']
        result[k]=pair
    assert len(result)==10 and not any(state['delta'].values())and state['rates']['left']==state['rates']['right']
    return result
def continuity(take):
    qa=take/'qa'
    old=prior(take)
    controls=read(SURVEY/'controls.json')
    original=read(PREVIOUS/'qa/handles.json')
    hand=read(PREVIOUS/'handoff.json')
    assert original['sha256']==read(old/'settings.json')['patch']
    assert controls['entry']['rates']==original['post']['rates']==hand['actual_one_sided']
    assert not any(controls['shift']['max_eval_error'].values())
    source={r['frame']-300:r for r in hand['samples']}
    future={r['frame']+636:r for r in read(SURVEY/'shift.json')['rows']}
    for f in range(285,301):
        pose=read(old/f'frames/{f:04}.json')['camera']
        check_pose(pose,T[f-300],f)
    metrics=read(SURVEY/'metrics.json')
    data={}
    for label,center,ref,state,outer in [('entry',0,source,controls['entry'],original['post']),
                                       ('exit',636,future,controls['post'],read(SURVEY/'shift.json')['state'])]:
        handles=slopes(state)
        assert handles==slopes(outer)
        samples=np.arange(-120,121)/8+center
        expected=('camera_world','position_m','rotation_quaternion_wxyz','global_time_s','lens_mm','focus_m','fstop',
                  'exposure_ev','shutter_position','shutter_frames','projection','fov_x_rad','fov_y_rad','clip_m')
        for f in samples:
            for key in expected:assert ref[f][key]==T[f][key],(label,f,key)
        # 左右の1/8f中央差分と、中心での実Bezierハンドルの導関数は別物。
        series=lambda k:np.array([T[f][k]for f in samples])
        speed=series('velocity_world_m_s')
        spin=series('angular_velocity_world_rad_s')
        accel=lambda k:np.array([np.subtract(T[f+.125][k],T[f-.125][k])*120 for f in samples])
        assert np.min(norm(speed))>0 and np.min(norm(spin))>0
        assert np.min((speed[1:]*speed[:-1]).sum(axis=1))>0
        exposure=read(SURVEY/(label+'_exposure.json'))
        assert exposure['count']==4097
        assert exposure['handle']==(original if not center else controls)['sha256']
        data[label]=dict(verified=len(samples),frame=samples.tolist(),actual_rates=state['rates'],channels=handles,
           shift_matches=True,metrics=metrics[label],exposure=exposure,velocity=speed.tolist(),omega=spin.tolist(),
           acceleration=accel('velocity_world_m_s').tolist(),alpha=accel('angular_velocity_world_rad_s').tolist(),
           positions=series('position_m').tolist(),fov_x=series('fov_x_rad').tolist(),fov_y=series('fov_y_rad').tolist(),
           projection=series('projection').tolist(),ev=series('exposure_ev').tolist(),targets=[T[f]['targets']for f in samples])
    for label in ('entry','exit','full','window','paper','entry_exposure','exit_exposure'):
        shutil.copyfile(SURVEY/(label+'.png'),qa/(label+'.png'))
    for label in ('assembly','horizon','lead_sight'):
        shutil.copyfile(STILL/'qa'/(label+'.png'),qa/(label+'.png'))
    data.update(trace=sha(SURVEY/'trace.json'),controls=sha(SURVEY/'controls.json'),previous=sha(old/'settings.json'),
        shift=sha(SURVEY/'shift.json'),previous_handoff=sha(PREVIOUS/'handoff.json'),recorded=sha(qa/'poses.json'),
        projection_units='1280x720',full=metrics['full'],g0=1416,g1=2052)
    dump(qa/'continuity.json',data)
    print('MATCH',data['entry']['verified'],data['exit']['verified'],flush=True)
def silver(im,f):
    w,h=im.size
    x,y0=T[f]['moon_px'][0],T[f]['horizon_y']
    l,t,r,b=[round(v)for v in ((x-22)*w/1280,(y0+24)*h/720,(x+22)*w/1280,(y0+124)*h/720)]
    assert 0<=l<r<=w and 0<=t<b<=h
    c=y(im)
    patch=c[t:b,l:r]
    return dict(box=[l,t,r,b],mean=float(patch.mean()),p95=float(np.percentile(patch,95)),
                whole=float(c.mean()),coverage=(r-l)*(b-t))
def boundary(take):
    qa=take/'qa'
    old=prior(take)
    A=read(old/'frames/0300.json')
    B=read(take/'frames/0000.json')
    assert A['camera']['stage']==1056 and B['camera']['frame']==0
    for k,v in A['camera'].items():
        if k not in ('frame','time_s','relative_frame','camera','stage'):assert v==B['camera'][k],k
    for k in ('sea','sky','grain','samples','min_samples','threshold'):assert A[k]==B[k],k
    src=image(old,300)
    dest=image(take,0)
    record=stats(src,dest)
    assert record['mae']<.12
    sheet(qa/'equal.png','G1416　同一カメラの共通露光　原画と差分、収録開始位置',
        [('S3 F300',src),('S4 F0',dest),('Absolute difference x24',delta_image(src,dest,24)),('S4 F1',image(take,1))])
    rows=[]
    for f in range(-15,58):
        folder,n=(old,f+300)if f<=0 else(take,f)
        row=dict(f=f,G=f+1416)
        for group in ('frames','decoded'):
            img=image(folder,n,group)
            row[group]=silver(img,f)
        if f>=0:
            row['approved']=silver(image(STILL,f),f)
            row['current']=silver(image(take,f),f)
            info=read(take/f'frames/{f:04}.json')
            row.update(weight=info.get('exterior_weight',int(f<=16)),open=info.get('fully_open',int(f<=16)),path=info['path'])
        rows.append(row)
    times=np.arange(-15,58)
    series=lambda key,item:np.array([row.get(key,{}).get(item,np.nan)for row in rows])
    panels=[(u,{k:series(k,u)for k in ('frames','decoded','approved')})for u in ('mean','p95','whole')]
    panels.append(('0-1',{k:np.array([row.get(k,np.nan)for row in rows])for k in ('weight','open')}))
    plot(qa/'lunar_entry.png','月光帯と室内光　月軸の左右22px・水平線下24〜124pxを出力に換算　F0は前作終端',times,panels,[0,1,16,17,56,57])
    data=dict(phase_same=True,origin=record,previous=sha(old/'frames/0300.png'),current=sha(take/'frames/0000.png'),rows=rows)
    for group in ('frames','decoded'):
        seq=[(old,n)for n in range(286,301)]+[(take,n)for n in range(1,16)]
        images=[image(p,n,group)for p,n in seq]
        for j in (0,1):
            sheet(qa/f'edge_{group}_{j+1}.png','接続15＋15コマ　共通F0を挿入せず等間隔　'+group,
                  [(f'G{i+1402}    S{j+3} F{seq[i][1]}',images[i])for i in range(15*j,15*j+15)],3,(448,252))
        data[group]=[stats(images[i],images[i-1])for i in range(1,30)]
    dump(qa/'reflection.json',data)
    print('F0',record,rows[15]['frames'],rows[16]['frames'],flush=True)
if __name__=='__main__':
    take=CACHE/sys.argv[1]
    continuity(take)
    boundary(take)

