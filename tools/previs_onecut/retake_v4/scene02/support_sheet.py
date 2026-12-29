"""離手前後の本カメラと真横、足元・握り・肘の同期確認。"""
from illumination import *
from score import norm


def check(folder):
    qa=folder/'qa'
    source=OUT/'angles06'
    data=read(folder/'support.json')
    take=capture(source)
    tracks={r['frame']:r for r in read(folder/'camera.json')['rows']}
    support={r['f']:r for r in data['rows']}
    origin={r[1]['f']:r[1]for r in read(folder/'hands.json')}
    dates=[707.5,718.5,720.,722.]
    assert len(take['frames'])==8
    t=np.array(sorted(support))
    def points(name):return np.array([tracks[f]['B']['points'][name] for f in t])
    def patch(key):return np.stack([tracks[f]['B']['px'][key][:2]for f in t])
    def rate(name):return norm(np.gradient(points(name),axis=0))*240
    foot={s:np.array([support[f][s]['gap_mm']for f in t])for s in 'LR'}
    limb={key:rate(key)for key in ('R_Upperarm','R_Forearm','R_Hand','grip','tip')}
    panels=[('sole mm',foot),('near mm',{s:np.minimum(a,14.)for s,a in foot.items()}),('speed m/s',limb)]
    for c in (0,1):panels.append(('screen xy'[0:7]+'xy'[c],{k:patch(k)[:,c]for k in ('R_Forearm','R_Hand','L_Foot','R_Foot','tip')}))
    plot(qa/'support_graph.png','足底の支持、肘の加速、槍の放出。第2段は14mmで上限、縦線は対応原画。',t,panels,dates)
    data['matches']={}
    items=[]
    cuts=[]
    for f in dates:
        tick=round(8*f)
        row=tracks[f]
        rec=read(source/'primary'/f'{tick:04}.json')
        for k in ('camera_world','projection','focus_m','shutter_frames'):
            assert rec['camera'][k]==row[k],(f,k)
        match={s:float(support[f][s]['gap_mm']) for s in 'LR'}
        match.update(elbow_speed=float(limb['R_Forearm'][t==f][0]),wrist_speed=float(limb['R_Hand'][t==f][0]),
            gripping=origin[f]['grip']['R']['held'],exposure=[f-.25,f+.25])
        for name in ('primary','side'):
            im=image(source/name,tick)
            info=read(source/name/f'{tick:04}.json')
            assert info['camera']['frame']==info['exposure_f']==f
            items.append((f"{name}  F{f:.1f}     L {match['L']:.1f} mm   R {match['R']:.1f} mm",im))
            cam=info['camera']
            vp=np.array(cam['projection'])@np.linalg.inv(cam['camera_world'])
            def px(k):
                vec=vp@np.r_[row['B']['points'][k],1]
                return [640,360]+vec[:2]/vec[3]*[640,-360]
            crops=[cut(im,px(k),310,240)for k in ('R_Forearm','R_Hand','L_Foot','R_Foot')]
            strip=Image.new('RGB',(1240,240))
            for j,crop in enumerate(crops):strip.paste(crop,(310*j,0))
            cuts.append((f"{name}  F{f:.1f}",strip))
            if name=='primary' and f.is_integer():
                d=matrix(source/name/f'{tick:04}.png',folder/'keys'/f'{int(f):04}.png',int(f))
                match['mae']=d['display']['full']['mae']
                assert d['accepted'],d['display']
        data['matches'][f]=match
    assert data['matches'][707.5]['R']<4 and data['matches'][718.5]['L']<4
    data['contact_near']={s:t[a<=5].tolist()for s,a in foot.items()}
    montage(qa/'support_views.png','投げの4時刻 ／ 左は本カメラ、右はBの右横から。L、R は各足の最低点と地表との差。',items,804,452,2)
    montage(qa/'support_details.png','本カメラと右側面の等倍 ／ 左から肘、握り、左足、右足。',cuts,1240,240,1)
    save(qa/'support_capture.json',take)
    save(qa/'support_motion.json',data)
    print('SUPPORT',data['matches'])

if __name__=='__main__':check(OUT/sys.argv[1])
