"""修正した前半原画の稜線、閃光、草の密度切替、橋渡し前後を色差と同時刻画像で確認する。"""
from sheets import *
from score import digest
from rushes import luma,spike,tiles



def check(take):
    qa=take/'qa'
    old=OUT/'still04/keys'
    early=OUT/'preview01/frames'
    now=take/'keys'
    group=[]
    for f in (214,341):
        for label,base in [('v3',OLD),('fault',early if f==214 else old),('new',now)]:
            group.append((label+' F'+str(f),image(base,f)))
    montage(qa/'repair.png','v3 ／ 修正前（F214は試写、F341は静止04） ／ 静止06',group,640,360,3)
    items=[]
    for f in range(211,221):
        for label,base in [('v3',OLD),('fault',early),('new',now)]:
            im=image(base,f).resize((1280,720),Image.Resampling.LANCZOS)
            items.append((f'{label}   F{f}',im.crop((0,650,1280,720))))
    montage(qa/'horizon.png','稜線の初出 ／ 下端70pxを比較。中央は途中で停止した480p試写の拡大。',items,704,42,3)
    for name,ids in [('sky',list(range(246,261))),('fields',[291,292,293,305,306,307,353,354,355]),
                     ('join',list(range(337,348))+[350]),('descent',[204,214,246,278,310,318,326,330,334,341,350,354,360,366,372,373,374,380])]:
        group=[(f'F{f}    {(f+359)/30:.3f}s',image(now,f))for f in ids]
        montage(qa/f'view_{name}.png','降下、稜線・雲と谷・草原の背景 ／ '+name,group,544,306,3)
    strips=[]
    for f in range(337,348):
        for lab,base in [('v3',OLD),('v4',now)]:
            strips.append((lab+'  F'+str(f),image(base,f).crop((0,279,1280,682))))
    montage(qa/'trees.png','同時刻の山脈・霞・樹木・草原の見え方 ／ 主カメラの原画から切り出し',strips,842,265,2)
    previous=None
    last=None
    seq=[]
    for f in sorted(int(p.stem)for p in now.glob('*.png')):
        img=image(now,f)
        a=luma(img)
        b=luma(image(OLD,f)) if f<=718 else None
        stats=dict(f=f,mean=float(a.mean()),bottom70=float(a[-70:].mean()),bottom_texture=float(a[-70:].std()),
                   sha256=digest(now/f'{f:04}.png'))
        if b is not None:
            diff=abs(a-b)
            stats.update(v3_mae=float(diff.mean()),v3_bottom70_mae=float(diff[-70:].mean()),
                         v3_sky_mae=float(diff[:220].mean()),v3_sha256=digest(OLD/f'{f:04}.png'))
        if f>=380 and (old/f'{f:04}.png').exists():
            c=luma(image(old,f))
            stats['before_mae']=float(abs(a-c).mean())
            stats['before_max']=float(abs(a-c).max())
        if f<=235:
            c=luma(image(early,f))
            down=luma(img.resize((854,480),Image.Resampling.LANCZOS))
            stats['rejected_lower42_mae']=float(abs(down[-42:]-c[-42:]).mean())
        if seq and seq[-1]['f']==f-1:
            stats['signed']=float(a.mean()-last.mean())
            stats['mae']=float(abs(a-last).mean())
            if len(seq)>1 and seq[-2]['f']==f-2:
                pulse=spike(previous,last,a)
                tile=spike(tiles(previous),tiles(last),tiles(a))
                seq[-1].update(spike=float(pulse.mean()),hot=float((pulse>32).mean()),cold=float((pulse< -32).mean()),
                              peak_tile=float(abs(tile).max()))
        previous=last
        last=a
        seq.append(stats)
    sky=[r for r in seq if 211<=r['f']<=260]
    join=[r for r in seq if 337<=r['f']<=347]
    assert len(join)==11
    assert max(r['v3_bottom70_mae'] for r in sky)<3.
    # v3の復元はF341まで。F342以降は新しい経路と視線へ移る。
    # 旧比較の上限超過も全て記録し、同条件での再起動の数値とは混同しない。
    legacy=[r['f']for r in join if r['v3_mae']>=6.]
    desc=read(qa/'descent.json')
    assert not desc['integer_checks']['now']['failed_frames']
    assert max(r['v3_mae']for r in join if r['f']<=341)<6.
    v3={r['frame']:r for r in read(OLD/'camera.json')['rows']}
    current={r['frame']:r for r in read(take/'camera.json')['rows']}
    for r in join:
        f=r['f']
        a,b=v3[f],current[f]
        unit=lambda q:np.divide(q,np.linalg.norm(q))
        x,y=map(lambda q:unit(q['rotation_quaternion_wxyz']),(a,b))
        r['v3_delta_camera']=dict(position_mm=float(np.linalg.norm(np.subtract(a['position_m'],b['position_m']))*1000),
            angle_deg=float(np.degrees(2*np.arccos(min(1,abs(x@y))))),
            fov_x_deg=float(np.degrees(2*np.arctan(a['sensor_mm']/(2*a['lens_mm']))-b['fov_x_rad'])))
    if legacy:print('REVIEW v3 MAE >= 6',legacy,flush=True)
    assert max(abs(r.get('signed',0))for r in sky)<2.
    assert max(abs(r.get('spike',0))for r in sky)<.3
    # 同じカメラで描いた後半も、別プロセスで同じ色になるか照合する。
    late=[r for r in seq if 'before_mae'in r]
    summary=dict(legacy_bridge_limit=6.,legacy_exceeded=legacy,matching_rail_until=341,sky_bottom_error=max(r['v3_bottom70_mae']for r in sky),sky_max_step=max(abs(r.get('signed',0)) for r in sky),
                 sky_max_spike=max(abs(r.get('spike',0)) for r in sky),bridge_max_error=max(r['v3_mae']for r in join),
                 late_error=max(r['before_mae']for r in late),late_checks=[r['f']for r in late])
    save(qa/'background.json',dict(samples=seq,metrics=summary,space='sRGB / 255, .2126R+.7152G+.0722B'))
    print('BACKGROUND',summary,flush=True)
    lighting=read(qa/'repeat.json')
    assert lighting['pass_all'] and len(lighting['witness'])>=15


if __name__=='__main__':check(OUT/sys.argv[1])
