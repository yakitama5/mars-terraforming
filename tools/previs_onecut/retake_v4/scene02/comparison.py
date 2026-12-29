"""原画、等速復号、v3の同番号対照と、投影上の重なり・飛翔の確認。"""
from replay import *
from sheets import cut
from score import norm
from PIL import ImageDraw
import itertools,math


def old_sequence():
    clip=OLD.with_suffix('.mp4')
    cmd=[*FFMPEG,'-i',clip,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as process:
        for j in range(718):
            data=process.stdout.read(1280*720*3)
            assert len(data)==1280*720*3,j
            yield Image.frombytes('RGB',(1280,720),data)
        assert not process.stdout.read(1)
    assert process.returncode==0


def panel(images,labels,width,height):
    canvas=Image.new('RGB',(len(images)*width,32+height),BG)
    d=ImageDraw.Draw(canvas)
    for i,(im,title) in enumerate(zip(images,labels)):
        x=i*width
        d.text((x+12,7),title,font=FONT,fill=WHITE)
        if im is not None:canvas.paste(im.resize((width,height),Image.Resampling.LANCZOS),(x,32))
        else:d.text((x+30,135),'v3 は F718 で終了',font=JP,fill=WHITE)
    return canvas


def triple(take):
    for f,im in enumerate(itertools.chain(old_sequence(),[None]*(END-718)),1):
        yield panel([im,captured(take,f,False),captured(take,f,True)],
             ['v3 720p decoded   F%03d'%f if f<=718 else'v3  END','v4 PNG   F%03d'%f,'v4 decoded   F%03d'%f],512,288)


def frame_focus(take,poses):
    for f in range(515,757):
        im=captured(take,f)
        axis=poses[f]
        if f<541:mode='site'
        elif f<549:mode='strike'
        elif f<568:mode='look up'
        elif f<590:mode='entrance'
        elif f<673:mode='track B'
        elif f<720:mode='aim'
        elif f<723:mode='release'
        else:mode='flight'
        k=np.array(im.size)/[1280,720]
        title=f"F{f}   {mode}    {axis['lens_mm']:.2f} mm"
        target=[640,380]
        label='center'
        if f<549:
            target=[700,534]
            label='ground'
        elif 568<=f<590:
            target=[325,392]
            label='left'
        elif 590<=f<720:
            target=axis['B']['px']['R_Hand'][:2]
            label='wrist'
        elif f>=720:
            p=axis['B']['px']
            target=(np.array(p['tip'][:2])+p['butt'][:2])*.5
            label='spear'
        region=cut(im,k*target,im.width//2,im.height//2)
        yield panel([im,region],[title,'2x    '+label],768,432)


def thrown(take,poses):
    for f in range(705,757):
        im=captured(take,f)
        s=captured(take,f,False)
        px=poses[f]['B']['px']
        k=np.array(im.size)/[1280,720]
        hand=k*px['R_Hand'][:2]
        shaft=k*(np.array(px['tip'][:2])+px['butt'][:2])*.5
        upper=panel([cut(z,hand,304,140)for z in [s,im]],[f'F{f}  B wrist   PNG',f'F{f}  B wrist   decoded'],760,350)
        lower=panel([cut(z,shaft,456,174)for z in [s,im]],[f'F{f}  spear   PNG',f'F{f}  spear   decoded'],760,290)
        board=Image.new('RGB',(1520,704),BG)
        board.paste(upper)
        board.paste(lower,(0,382))
        yield board


def overlap(take,poses):
    records=[]
    for tick in range(716*8,756*8+1):
        f=tick/8
        r=poses[f]
        arm=r['A']
        hand=r['B']
        animal=r['animal']['tripo::Head_1']
        p=hand['px']
        a=arm['px']['R_Upperarm']
        c=animal['px']
        records.append(dict(f=f,hand_arm_px=norm(np.subtract(p['R_Hand'][:2],a[:2])),
               hand_arm_m=norm(np.subtract(hand['points']['R_Hand'],arm['points']['R_Upperarm'])),
               hand_depth_m=p['R_Hand'][2],arm_depth_m=a[2],
               tip_depth_m=p['tip'][2],butt_depth_m=p['butt'][2],head_depth_m=c[2],
               tip_lead_px=p['tip'][0]-c[0],butt_lead_px=p['butt'][0]-c[0],
               body_lead_m=float(np.subtract(hand['points']['tip'],animal['p'])@D),
               projected_length_px=norm(np.subtract(p['tip'][:2],p['butt'][:2]))))
    heads=[r for r in records if 718<=r['f']<=724]
    animals=[r for r in records if 732<=r['f']<=756]
    summary=dict(min_arm_gap=min(heads,key=lambda a:a['hand_arm_px']),f722=next(r for r in heads if r['f']==722),
                 f741=next(r for r in animals if r['f']==741),
                 tip_ahead_world=next((r['f']for r in animals if r['body_lead_m']>0),None),
                 tip_ahead_image=next((r['f']for r in animals if r['tip_lead_px']>0),None),
                 butt_ahead_image=next((r['f']for r in animals if r['butt_lead_px']>0),None),
                 terminal=records[-1])
    save(take/'qa/overlap.json',dict(units='世界mと1280x720投影px。基準点間距離であり二つの皮膚間の最近接距離は示さない。',summary=summary,samples=records))
    def groups(keys):return {k:[r[k]for r in records]for k in keys}
    plot(take/'qa/overlap.png','手と先行者、槍と頭部の投影と奥行き ／ 深度はカメラ前方が正。先行量は頭部基準からの水平画素差。',[r['f']for r in records],[
         ('hand px',groups(['hand_arm_px'])),('hand m',groups(['hand_arm_m','hand_depth_m','arm_depth_m'])),
         ('depth m',groups(['tip_depth_m','butt_depth_m','head_depth_m'])),
         ('lead px',groups(['tip_lead_px','butt_lead_px'])),('lead m',groups(['body_lead_m'])),('length px',groups(['projected_length_px']))],
         [719.75,720,720.25,722,732,741,756])
    print('FRONTS',{k:v for k,v in summary.items()if not isinstance(v,dict)},flush=True)


def motion(take,poses):
    qa=take/'qa'
    chosen=[r for r in poses.values()if 521<=r['frame']<=590]
    t=np.array([r['frame']for r in chosen])
    v=np.array([r['velocity_world_m_s']for r in chosen])
    w=np.degrees([r['angular_velocity_world_rad_s']for r in chosen])
    pitch=np.degrees([math.asin(-r['camera_world'][2][2])for r in chosen])
    exposure=[]
    for f in range(522,590):
        a,b=poses[f-.25],poses[f+.25]
        matrix=np.asarray(a['camera_world'])[:3,:3].T@np.asarray(b['camera_world'])[:3,:3]
        theta=np.degrees(np.arccos(np.clip((np.trace(matrix)-1)/2,-1,1)))
        if a['camera_world']==b['camera_world']:theta=0.
        exposure.append(dict(f=f,shutter_rotation_deg=theta,shutter_travel_m=norm(np.subtract(a['position_m'],b['position_m'])),
            static_ground_px=norm(np.subtract(a['static_ground_px'][:2],b['static_ground_px'][:2]))))
    held=[r for r in exposure if 536<=r['f']<=545]
    assert all(max(r['shutter_rotation_deg'],r['static_ground_px'],r['shutter_travel_m'])==0 for r in held)
    save(qa/'impact_motion.json',dict(peak_rotation=max(exposure,key=lambda r:r['shutter_rotation_deg']),exposures=exposure))
    plot(qa/'impact_motion.png','等倍の踏み込みと股下 ／ F535.75〜545.25 は三脚固定。速度・角速度は世界軸。',t,[
         ('m/s',{'speed':norm(v)}),('deg/s',dict(X=w[:,0],Y=w[:,1],Z=w[:,2],norm=norm(w))),
         ('tilt deg',{'pitch':pitch}),('height m',{'height':[r['height_m']for r in chosen]}),
         ('lens mm',{'lens':[r['lens_mm']for r in chosen]})],[535.75,541,545.25,551,554,558,565,575,590])


def decoded_sheets(take,poses):
    qa=take/'qa'
    groups=[('sky',range(244,256)),('grass',[310,341,364,380,393,406,421,430,458,478,498,524]),
            ('foot',range(534,546)),('under',range(546,570)),('arrive',range(570,594)),('chase',range(594,714,5)),
            ('near',range(718,726)),('clear',range(733,757))]
    for name,frames in groups:
        for k in range(0,len(frames),12):
            data=[(f'F{f}   {poses[f]["lens_mm"]:.1f}mm',captured(take,f)) for f in frames[k:k+12]]
            montage(qa/f'decoded_{name}_{k//12+1}.png','復号後の画面 ／ '+name,data,528,297,3)
    for i,ids in enumerate((range(717,725),range(729,737),range(737,745),range(745,753),range(753,757))):
        data=[]
        for f in ids:
            im=captured(take,f)
            p=poses[f]['B']['px']
            pivot=p['R_Hand'][:2]if i==0 else (np.array(p['tip'][:2])+p['butt'][:2])*.5
            clip=cut(im,np.asarray(pivot)*np.array(im.size)/[1280,720],336 if i==0 else 432,156)
            data.append((f'F{f}    decoded',clip))
        montage(qa/f'enlarged_{i}.png','掌と腕の重なり、槍の抜け ／ 2倍表示、時刻補間なし。',data,672 if i==0 else 864,312,2)


def main(take,trace_only=False):
    (take/'qa').mkdir(exist_ok=True)
    poses={r['frame']:r for r in read(take/'camera.json')['rows']}
    overlap(take,poses)
    motion(take,poses)
    if trace_only:return
    decoded_sheets(take,poses)
    qa=take/'qa'
    videos={}
    for name,frames,count in [('comparison',triple(take),END),('chase',frame_focus(take,poses),242),('throw',thrown(take,poses),52)]:
        videos[name]=play(qa/f'{name}.mp4',frames,count)
    save(qa/'playback.json',dict(previous_sha256=digest(OLD.with_suffix('.mp4')),videos=videos))


if __name__=='__main__':main(OUT/sys.argv[1],'trace' in sys.argv)
