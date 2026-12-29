"""演技と把持の数値比較。旧版にない測定は空欄。時刻は章内30fps。"""
from sections import ROOT,OLD,np,json
from PIL import Image,ImageDraw
import sys
def extent(values):
    series=np.array([v for v in values if v is not None])
    if not len(series):return None
    return [round(float(v),5)for v in [series.min(),np.median(series),series.max()]]
def stats(rows):
    def between(start,end,extract):
        return extent(extract(r)for t,r in rows.items()if start<=t<=end)
    draw=[r for t,r in rows.items()if 269<=t<=307.5]
    stroke=[r for r in draw if r['f']>=270]
    line=np.array([r['length']for r in stroke])
    time=np.array([r['f']/30 for r in stroke])
    speed=np.diff(line)/np.diff(time)
    # 描線材質にはv3/drafting.strokeの1/8フレーム鍵が直線補間で入る。
    x=np.arange(301)/8.
    length=158.2*np.where(x<5.,x*x/325.,np.where(x<=32.5,(x-2.5)/32.5,1.-(37.5-x)**2/325.))
    along=np.interp(time*30.-270.,x,length)
    error=np.hypot(line-along,[r['lateral']for r in stroke])
    edge=np.array([r['ruler'][0]for r in draw])*1000
    ruler_dist=np.linalg.norm(edge-edge[0],axis=1)
    rows2={k:r for k,r in rows.items()if int(k)==k}
    return dict(samples=len(rows),draw_samples=len(draw),contact_window=[269,307.5],stroke_window=[270,307.5],
        faults={k:r['issues']for k,r in rows.items()if r['issues']},
        thinking=dict(wrist_deg=between(110,130,lambda r:r['wrist']['L']['bend']),
            index_gap_mm=between(110,130,lambda r:r['d']['LIndex/face']),
            thumb_gap_mm=between(110,130,lambda r:r['d']['LThumb/face']),
            elbow_gap_mm=between(110,130,lambda r:r['floor']['paper/LElbow'][0])),
        draw=dict(stroke_mm=round(float(line[-1]-line[0]),4),
            tip_mean_mm_s=round(float((line[-1]-line[0])/(time[-1]-time[0])),4),
            tip_peak_mm_s=round(float(speed.max()),4),
            graphite_projection_mm=extent(error),
            lead_gap_mm=extent(r['floor']['paper/pencil'][0]for r in draw),
            tracking_error_mm=extent(r['lateral']for r in draw),
            support_gap_mm=extent(r['d']['LLimb/ruler']for r in draw),
            support_index_mm=extent(r['d'].get('LIndex/ruler')for r in draw),
            support_middle_mm=extent(r['d'].get('LMid/ruler')for r in draw),
            ruler_travel_mm=extent(ruler_dist),
            grip_gap_mm={k:between(198,350,lambda r:r['d'][k+'/pencil'])for k in ['RIndex','RThumb','RMid']},
            arm_deg=between(269,307.5,lambda r:r['wrist']['R']['bend']),
            support_height_mm=between(269,307.5,lambda r:min(v[0]for k,v in r['floor'].items()if k.endswith(('/RArm','/RElbow','/band'))))),
        cuff=dict(gap_mm=between(190,350,lambda r:r['d'].get('band/RArm')),
            table_gap_mm=between(190,350,lambda r:r['floor'].get('desk/band',[None])[0]),
            original_shirt_overlaps={str(k):rows2[k]['overlaps']for k in (190,230,270,290,307,325,350)if k in rows2}))
def draw(name):
    folder=ROOT/name
    after={r['f']:r for r in json.loads((folder/'report.json').read_text())}
    before={r['f']:r for r in map(json.loads,(OLD/'complete.jsonl').open())if r['f'] in after}
    result={'order':'min, median, max','v5':stats(before),name:stats(after)}
    (folder/'contacts.json').write_text(json.dumps(result,indent=2))
    for key in (name,'v5'):print(key,str(result[key])[:660])
    board=Image.new('RGB',(1450,1050),'#101921')
    p=ImageDraw.Draw(board)
    p.text((38,22),'F110-350     /     Contact and movement     /     30 fps',font_size=24)
    colors=['#f2a667','#6ddccc']
    for i,label in enumerate(['v5',name]):p.text((1100+145*i,24),label,fill=colors[i],font_size=20)
    defs=[('L wrist bend   deg',108,133,8.,22.,lambda r:r['wrist']['L']['bend']),
          ('L index to chin   mm',108,133,0.,1.,lambda r:r['d']['LIndex/face']),
          ('R elbow above paper   mm',210,330,0.,180.,lambda r:r['arms']['R_Forearm'][0][2]*1000-782.5),
          ('R wrist bend   deg',210,330,0.,25.,lambda r:r['wrist']['R']['bend']),
          ('R arm, sleeve or hand to table / paper   mm',255,309,0.,45.,lambda r:min(v[0]for k,v in r['floor'].items()if k.endswith(('/RArm','/RElbow','/band')))),
          ('L hand to ruler   mm',249,325,0.,1.,lambda r:r['d']['LLimb/ruler']),
          ('Lead to paper   mm',269,307.5,0.,.20,lambda r:r['floor']['paper/pencil'][0]),
          ('Line drawn   mm',269,307.5,0.,165.,lambda r:r['length'])]
    for i,(title,start,end,y0,y1,get)in enumerate(defs):
        x=85+(i%2)*703
        y=102+i//2*239
        p.text((x,y-30),title,font_size=19)
        for j in range(5):
            h=y+159-159*j/4
            p.line([x,h,x+595,h],fill='#40505a')
            p.text((x-56,h-8),f'{y0+(y1-y0)*j/4:.3g}',fill='#9fb6c6',font_size=14)
            v=x+595*j/4
            p.text((v-14,y+168),f'{start+(end-start)*j/4:.1f}',fill='#9fb6c6',font_size=14)
        for rows,color in zip([before,after],colors):
            pts=[(x+595*(f-start)/(end-start),y+159-159*np.clip((get(r)-y0)/(y1-y0),0.,1.))for f,r in rows.items()if start<=f<=end]
            if len(pts)>1:p.line(pts,fill=color,width=3)
    board.save(folder/'motion.png')
if __name__=='__main__':draw(sys.argv[1])
