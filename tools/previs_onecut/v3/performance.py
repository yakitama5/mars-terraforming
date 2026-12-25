"""左右の支持と空中姿勢を別々に評価。画角、進行軸、人体のいずれでも比較できる記録を残す。"""
import sys
import json
import numpy as np
from run import OUT


def signed(v,forward):
    return np.degrees(np.arctan2(-v@forward,-v[2]))


def interval(a):
    return [float(np.min(a)),float(np.max(a))]


def record(p,camera):
    b={k:np.asarray(v) for k,v in p['bones'].items()}
    f=np.asarray(p['forward'])
    l=np.cross([0,0,1],f)
    hand=p['grips'][0]
    rear=min('LR',key=lambda s:b[s+'_Foot']@f)
    dirs=[b[rear+'_'+k] for k in ('Thigh','Calf','Foot','ToeBase')]
    leg,shin,foot=dirs[2]-dirs[0],dirs[2]-dirs[1],dirs[3]-dirs[2]
    body=b['Head']-b['Pelvis']
    spear=np.asarray(p['grip_world'])[:3,0]
    to_grip=np.asarray(hand['center'])-b['Pelvis']
    m=np.linalg.inv(camera)
    xyz=np.array(dirs)@m[:3,:3].T+m[:3,3]
    uv=xyz[:,:2]/(-xyz[:,2:])
    shift=uv[2]-uv[1]
    return dict(rear=rear,hip_to_ankle_deg=signed(leg,f),shin_deg=signed(shin,f),
         foot_deg=signed(foot,f),screen_shin_deg=float(np.degrees(np.arctan2(shift[0],-shift[1]))),
         lean_deg=float(np.degrees(np.arctan2(body@f,body[2]))),
         carry_deg=float(np.degrees(np.arcsin(spear[2]))),
         grip_above_pelvis_m=float(to_grip[2]),grip_above_head_m=float(to_grip[2]-body[2]),
         grip_forward_m=float(to_grip@f),grip_lateral_m=float(to_grip@l),
         lane=float(l@b['Pelvis']),pelvis=b['Pelvis'].tolist(),forward=f.tolist())


def bounds(samples,key):
    return interval([s[key] for s in samples])


def diff_degrees(a,b):
    return abs((a-b+180)%360-180)


def compare(folder):
    d=json.loads((folder/'camera.json').read_text())
    t=[r for r in d['rows'] if r['frame']>=618]
    poses=[[record(p,r['camera_world']) for p in r['hunters']] for r in t]
    rows=[dict(frame=r['frame'],poses=q) for r,q in zip(t,poses)]
    active=[r for r in rows if r['frame']>=662]
    body=[]
    for i in range(3):
        people=[r['poses'][i] for r in active]
        keys=['lean_deg','carry_deg','grip_above_pelvis_m','grip_above_head_m','grip_forward_m',
              'grip_lateral_m','hip_to_ankle_deg','shin_deg','screen_shin_deg','lane']
        joints=[h for r in t for h in r['hunters'][i]['grips']]
        feet=[]
        for r in t:
            p=r['hunters'][i]
            f=p['nearest_support']
            if abs(f-r['frame'])>.5 or (feet and feet[-1]['f']==f):
                continue
            v=min(p['toe_markers'].values(),key=lambda v:v[2])
            feet.append(dict(f=f,point=v))
        step=[float(np.linalg.norm(np.subtract(a['point'][:2],b['point'][:2]))) for a,b in zip(feet,feet[1:])]
        body.append(dict(bounds={k:bounds(people,k) for k in keys},hands={side:dict(
            offset_m=j[0]['offset'],shaft_contact_min_samples=min(h['samples'] for h in j),
            sight_samples=sum(bool(h.get('sight')) for h in j),
            hidden_center_frames=[f for f,h in zip([r['frame'] for r in t],j,strict=True)
                                 if h.get('sight') and h['sight'][1]['group']!=side+'_Hand'],
            hidden_all_rays=[f for f,h in zip([r['frame'] for r in t],j,strict=True)
                             if h.get('sight') and not any(k['group']==side+'_Hand' for k in h['sight'])],
            pad_intervals_max_mm=np.max([h['pads_mm'] for h in j],axis=0).tolist())
            for side in 'LR' if (j:=[h for h in joints if h['side']==side])},
            support_frames=[r['f'] for r in feet],step_xy_m=interval(step),mean_step_m=float(np.mean(step))))
    watch=[]
    for r in active:
        for a,b in ((0,1),(0,2),(1,2)):
            x,y=r['poses'][a],r['poses'][b]
            if max(diff_degrees(x[k],y[k]) for k in ('hip_to_ankle_deg','shin_deg','screen_shin_deg'))<5:
                watch.append((r['frame'],a,b))
    def separation(r):
        a,b,c=r['poses']
        return [float(np.subtract(x['pelvis'],y['pelvis'])@np.array(x['forward'])) for x,y in ((a,b),(b,c))]
    all_legs=json.loads((folder/'limbs.json').read_text())
    motion=[r for r in all_legs if r['frame']>=610 and not r['frame']%1]
    def z(k):
        return np.array([r['body'][k]['z_m'] for r in motion])
    def response(sig,before_toss=False):
        src=z('Spine_4')
        if before_toss:
            # 自発的に巻き上げた鼻を走行由来の遅延として集計しない。
            mask=np.array([r['frame']<=631 for r in motion])
            src=src[mask]
            sig=sig[mask]
        scores=[float(np.corrcoef(src[5:-5],sig[5+i:len(sig)-5+i])[0,1]) for i in range(-5,6)]
        lag=int(np.argmax(scores))-5
        return dict(lag=lag,score=max(scores),all_lags=scores,frames=[610,631 if before_toss else 718])
    follow={name:response(z(name),name=='Head_5') for name in ('Head_0','Head_1','Head_5')}
    # 毛束の変位には曲げと根元の移動を加算する。
    coat=np.array([r['coat']['Chest lag'] for r in d['rows'] if r['frame']>=610])
    from column_math import LAG_UNIT
    follow['hair_guide']=response(z('Spine_4')+coat*LAG_UNIT*5.26486)
    # 長さ一定の支持ボーンが荷重中に滑らないことを時刻列から測る。
    contacts=[]
    data=[r for r in all_legs if r['frame']>=540]
    for i in range(4):
        support=[]
        for r in data:
            leg=r['legs'][i]
            if leg['support']:
                support.append((r['frame'],leg['joint_world'][3]))
            if support and (not leg['support'] or r==data[-1]):
                v=np.array([pt for f,pt in support])
                contacts.append(dict(leg=i,first=support[0][0],last=support[-1][0],
                    span_mm=float(1000*np.linalg.norm(np.ptp(v[:,:2],axis=0)))))
                support=[]
    # 肩と腰を結ぶ進行接線を使い、左右の脚の間を通過する時刻を求める。
    radial=np.arctan2(.986,.165)
    basis=np.array([[np.cos(radial),np.sin(radial)],[-np.sin(radial),np.cos(radial)]])
    segment=[r for r in data if 540<=r['frame']<=639]
    cross=[]
    for i in range(4):
        where=[]
        for row in segment:
            p=np.array(row['legs'][i]['joint_world'][2])-row['camera']
            where.append([row['frame'],*(basis@p[:2]),p[2]])
        for a,b in zip(where,where[1:]):
            if a[1]<0<=b[1]:
                cross.append(dict(leg=i,frame=b[0],lateral_m=b[2],height_m=b[3]))
    cross.sort(key=lambda e:e['frame'])
    report=dict(samples=rows,actors=body,recheck_degrees_5=watch,underpass=cross,
        lead_m=[separation(r) for r in (active[0],active[-1])],follow=follow,
        max_pivot_slip_mm=max(c['span_mm'] for c in contacts),footfalls=contacts)
    (folder/'performance.json').write_text(json.dumps(report,allow_nan=False,ensure_ascii=False,indent=2))
    print('ACTING',watch,report['lead_m'],[(k,m['lag'],round(m['score'],3)) for k,m in follow.items()])
    print('SLIP_MM',report['max_pivot_slip_mm'])
    for p in body:
        print('RUN',p['bounds']['lean_deg'],p['bounds']['carry_deg'],p['mean_step_m'])


if __name__=='__main__':
    compare(OUT/sys.argv[1])
