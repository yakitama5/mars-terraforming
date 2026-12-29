"""右掌の2方向を同じカメラ条件で比較し、実際の接触・離手の測定値を添える。"""
import hashlib
import json
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from board import DEST,read


def main(before,after):
    take=DEST/after
    qa=take/'qa'
    qa.mkdir(exist_ok=True)
    records={}
    for folder in [DEST/before,take]:
        rows=read(folder/'grip.json')
        held=[r for r in rows if r['frame']<=688]
        wrapped=[r for r in rows if r['frame']<685]
        pads=np.array([r['pads_mm'] for r in wrapped],dtype=float)
        timings=[r for r in rows if r['frame']>=686]
        records[folder.name]=dict(count=len(rows),hits=sum(r['hits'] for r in rows),
            slip_max_mm=max(r['slip_mm'] for r in held),
            pad_max_mm=np.nanmax(pads,axis=0).tolist(),pad_missing=np.isnan(pads).sum(0).tolist(),
            min_wrist_deg=min(r['wrist_from_rest_deg'] for r in held),
            max_wrist_deg=max(r['wrist_from_rest_deg'] for r in held),
            release=next((r['frame'] for r in rows if r['slip_mm']>.1),None),
            mean_palm_RDU=np.mean([r['projected_palm_normal'] for r in rows if 620<=r['frame']<=675],axis=0).tolist(),
            first_lead_mm=[(r['frame'],r['lead_mm']) for r in rows if 680<=r['frame']<=689 and not r['frame']%1],
            throw_samples=timings)
    (qa/'contacts.json').write_text(json.dumps(records,indent=2))
    print(json.dumps({k:{n:m for n,m in r.items() if n!='throw_samples'} for k,r in records.items()},indent=2))
    for shot in (take/'views').glob('*.png'):
        prior=DEST/before/'views'/shot.name
        if not prior.is_file():continue
        images=[]
        a,b=[read(img.with_suffix('.json'))for img in (prior,shot)]
        for k in ['frame','source','view_offset','lens','mb','samples','tracking']:
            assert a[k]==b[k],(k,a[k],b[k])
        assert np.max(abs(np.array(a['camera'])[:3,:3]-np.array(b['camera'])[:3,:3]))<1.e-4
        for png in [prior,shot]:
            m=read(png.with_suffix('.json'))
            assert m['sha256']==hashlib.sha256(png.read_bytes()).hexdigest()
            im=Image.open(png).convert('RGB')
            images.append(im)
        w,h=images[0].size
        assert images[1].size==(w,h)
        page=Image.new('RGB',(2*w+4,h+44),'#111923')
        draw=ImageDraw.Draw(page)
        for i,(im,text) in enumerate(zip(images,(before,after))):
            page.paste(im,(i*(w+4),44))
            draw.text((i*(w+4)+8,7),f'{text}   /   F{shot.stem}   /   58 mm   /   MB .5   /   1:1',
                      fill='#e8dfc5',font=ImageFont.load_default(size=18))
        page.save(qa/('contact-'+shot.name))


if __name__=='__main__':main(*sys.argv[1:])
