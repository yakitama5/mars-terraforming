"""同一画角の反射と足首の毛の露出。肘・手首・背・足首の検査領域を比較。"""
import json,sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from board import DEST

REGIONS={541:(390,110,160,160),600:(233,241,10,10),624:(247,241,10,10),639:(218,135,69,151),
         612:(590,158,118,123),649:(600,143,130,131)}


def main(a,b):
    rows={}
    page=Image.new('RGB',(4*326,3*360),'#111923')
    draw=ImageDraw.Draw(page)
    font=ImageFont.load_default(size=16)
    for j,(f,(left,top,w,h))in enumerate(REGIONS.items()):
        rec={}
        for col,name in enumerate((a,b)):
            folder=DEST/name
            fn=folder/f'frames/{f:04}.png'
            if not fn.exists():continue
            m=Image.open(fn).convert('RGB')
            v=np.asarray(m)[top:top+h,left:left+w]
            y=v.astype(float)@np.array([.2126,.7152,.0722])
            chroma=v.astype(float).max(2)-v.astype(float).min(2)
            re=rec[name]=dict(box=[left,top,w,h],mean_rgb=np.mean(v,axis=(0,1)).tolist(),luma=np.percentile(y,[5,50,95]).tolist(),
                edge=float(abs(y[:,1:]-y[:,:-1]).mean()),mean_chroma=float(chroma.mean()))
            if f==639:
                rec[name]['forearm']={}
                for start in (166,220):
                    arm=np.array(m,dtype=float)[start:start+30,240:263]@np.array([.2126,.7152,.0722])
                    rec[name]['forearm'][start]=dict(dx=float(abs(np.diff(arm,axis=1)).mean()),median=float(np.median(arm)))
            x=(2*(j%2)+col)*326
            t=(j//2)*360
            l=left+w//2-80
            u=top+h//2-80
            crop=m.crop((l,u,l+160,u+160)).resize((320,320),Image.Resampling.NEAREST)
            page.paste(crop,(x,t+32))
            draw.text((x+8,t+6),f"F{f}   {name}    RGB {' '.join(str(round(k))for k in re['mean_rgb'])}",fill='#dfe6e9',font=font)
        rows[f]=rec
    out=DEST/b/'qa'
    out.mkdir(exist_ok=True)
    (out/f'finish-{a}.json').write_text(json.dumps(rows,indent=2))
    page.save(out/f'finish-{a}.png')
    for f,r in rows.items():print(f,[np.round(d['mean_rgb'],1).tolist() for d in r.values()],[np.round(d['luma'],1).tolist()for d in r.values()])


if __name__=='__main__':main(*sys.argv[1:])
