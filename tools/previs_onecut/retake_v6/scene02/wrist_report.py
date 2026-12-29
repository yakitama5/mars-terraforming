"""投影での折れ角と柄の中心・肘や親指などの読み取り位置を比較する。"""
from pathlib import Path
import numpy as np
import sys,json
from PIL import Image,ImageDraw,ImageFont
from board import DEST,read


def projected(take):
    rows=read(take/'grip.json')
    tr={r['frame']:r for r in read(take/'trajectory.json')['rows']}
    def angle(a,b):
        return float(np.degrees(np.arccos(np.clip(a@b/np.linalg.norm(a)/np.linalg.norm(b),-1,1))))
    result={}
    for row in rows:
        f=row['frame']
        if f>688:continue
        m=tr[f]
        q=np.array(m['quaternion'])
        w,x,y,z=q/np.linalg.norm(q)
        rot=np.array(((1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)),
                      (2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)),
                      (2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y))))
        pts=np.array([row[k]for k in ('elbow','hand','grip')])
        local=(pts-np.array(m['position']))@rot
        pixels=np.array([427,240])+local[:,:2]/(-local[:,2:])*854*m['lens']/36*np.array([1,-1])
        result[f]=dict(frame=f,pixels=pixels.tolist(),angle_deg=angle(*np.diff(pixels,axis=0)),
                       world_deg=angle(*np.diff(pts,axis=0)),normal=row['projected_palm_normal'])
    return result


def compare(before,after):
    records={n:projected(DEST/n)for n in (before,after)}
    out=DEST/after/'qa'
    out.mkdir(exist_ok=True)
    (out/f'axis-{before}.json').write_text(json.dumps({key:list(values.values()) for key,values in records.items()},indent=2))
    frames=[n for n in (600,639,649,655,658,664,685,686,688)if all((DEST/key/f'frames/{n:04}.png').exists()and n in values for key,values in records.items())]
    page=Image.new('RGB',(1040,60+len(frames)*286),'#111923')
    pen=ImageDraw.Draw(page)
    font=ImageFont.load_default(size=17)
    pen.text((16,20),'Scene 2     /     Elbow, wrist and shaft center    /    Screen angle    /    1:1',font=font,fill='#d8cfc0')
    for k,f in enumerate(frames):
        for j,(name,d) in enumerate(records.items()):
            m=d[f]
            x0=8+518*j
            y0=60+286*k
            color=('#72ddc9','#ffc66f')[j]
            pen.text((x0+5,y0+6),f"F{f}    {name}    {m['angle_deg']:.1f} deg    palm R {m['normal'][0]:+.3f}",font=font,fill=color)
            p=np.array(m['pixels'])
            l,t=np.clip(p.mean(axis=0).astype(int)-[251,120],[0,0],[352,240])
            page.paste(Image.open(DEST/name/f'frames/{f:04}.png').crop((l,t,l+502,t+240)),(x0,y0+34))
            a=p-[l,t]+[x0,y0+34]
            pen.line([tuple(u)for u in a],fill=color,width=2)
            for x,y in a:
                pen.ellipse((x-3,y-3,x+3,y+3),fill=color,outline='#111923')
    page.save(out/f'axis-{before}.png')


if __name__=='__main__':compare(*sys.argv[1:])
