"""肩越しへの転換と離手の比較。非一様の標本は出力フレームを秒に換算後に微分。"""
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from board import DEST,read


def data(name):
    folder=DEST/name
    seq=read(folder/'grip.json')
    rows={r['frame']:r for r in seq}
    full=[r for r in seq if 680<=r['frame']<=690]
    carried=[r for r in seq if 619<=r['frame']<=667]
    wrist=np.array([r['projected_palm_normal'] for r in full])
    trajectory=read(folder/'trajectory.json')['rows']
    indexed={r['frame']:r for r in trajectory}
    def peak(field):
        row=max((r for r in full if r['frame']<=688),key=lambda r:r[field])
        return dict(frame=row['frame'],value=row[field])
    summary=dict(held_normal=np.mean([r['projected_palm_normal']for r in carried],axis=0).tolist(),
        forward_peak={k:peak(k+'_forward_mps')for k in ('shoulder','elbow','hand','grip')},
        speed_peak={k:peak(k+'_mps')for k in ('shoulder','elbow','hand','grip')},
        relative_peak=peak('lead_mm'),hand_to_shaft_max_mm=max(r['slip_mm']for r in seq if r['frame']<=688),
        contacts=sum(r['hits']for r in seq),release=next(r['frame']for r in seq if r['slip_mm']>.1),
        max_wrist_change_deg=float(np.degrees(np.arccos(np.clip((wrist[1:]*wrist[:-1]).sum(1),-1,1))).max()),
        plant_source=sorted(set(r['nearest_plant_source']for r in seq if r['frame']>=659)))
    for row in seq:
        n=row['frame']
        cam=np.array(indexed[n]['position'])
        row.update(shoulder_distance=float(np.linalg.norm(cam-row['shoulder'])))
    return rows,summary


def compare(before,after):
    out=DEST/after/'qa'
    out.mkdir(exist_ok=True)
    records,profiles={},{}
    for name in (before,after):
        rows,summary=data(name)
        records[name]=rows
        profiles[name]=summary
    assert records[before].keys()==records[after].keys()
    pairs=[]
    for f in records[before]:
        a,b=records[before][f],records[after][f]
        assert a['source']==b['source']
        diffs={tag:b[tag]-a[tag]for tag in ('shoulder_distance','wrist_from_rest_deg','lead_mm','elbow_mps','grip_mps')}
        pairs.append(dict(frame=f,source=a['source'],delta=diffs,
            normal_deg=float(np.degrees(np.arccos(np.clip(np.dot(a['projected_palm_normal'],b['projected_palm_normal']),-1,1)))),
            shoulder_delta_mm=float(1000*np.linalg.norm(np.subtract(a['shoulder'],b['shoulder'])))))
    (out/f'motion-{before}.json').write_text(json.dumps(dict(summary=profiles,pairs=pairs),indent=2))
    page=Image.new('RGB',(1440,860),'#111923')
    draw=ImageDraw.Draw(page)
    amber='#ffc66f';teal='#72ddc9';blue='#485965';white='#f5f4ec'
    def label(x,y,text,size=17,fill=white):
        draw.text((x,y),text,font=ImageFont.load_default(size=size),fill=fill)
    label(36,24,'Scene 2   /   Winding up and release   /   30 fps',26)
    label(991,26,before,23,teal)
    label(1175,26,after,23,amber)
    for panel,(key,caption,start,finish) in enumerate((
            ('shoulder_distance','Lens to shoulder (m)',632,688),('lead_mm','Elbow ahead of wrist (mm)',680,690),
            ('elbow_mps','Elbow speed (m/s)',680,690),('grip_mps','Shaft speed (m/s)',680,690))):
        x=62+704*(panel%2);y=123+382*(panel//2)
        label(x,y-40,caption,21)
        w,h=600,265
        values=[row[key]for rows in records.values()for n,row in rows.items()if start<=n<=finish]
        low=min(min(values),0)
        high=max(max(values),1)
        def point(n,v):return x+w*(n-start)/(finish-start),y+h*(1-(v-low)/(high-low))
        for v in np.linspace(low,high,5):
            a,b=point(start,v)
            draw.line((a,b,x+w,b),fill=blue)
            label(a-49,b-7,f'{v:.1f}',14)
        for f in np.linspace(start,finish,6):
            u,b=point(f,low)
            label(u-17,b+10,f'F{round(f)}',16)
        u,_=point(688,0)
        draw.line((u,y,u,y+h),fill='#b87562',width=2)
        for name,color in [(before,teal),(after,amber)]:
            draw.line([point(n,row[key])for n,row in records[name].items()if start<=n<=finish],fill=color,width=3)
    page.save(out/f'motion-{before}.png')
    for key,summary in profiles.items():print(key,summary)


if __name__=='__main__':compare(*sys.argv[1:])
