"""画角をそろえた等倍原画、縮小比較、画面領域ごとの輝度と細部の比較。"""
import json,sys,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
BASE=Path(__file__).resolve().parents[2]
ROOT=BASE/'assets/v6_retake_assets/scene04'
OLD=BASE/'assets/v4_retake_assets/scene04/final01'
ROIS={120:dict(lamp=(211,331,353,372),forehead=(963,234,991,281),desk=(270,589,441,659),shelf=(115,117,203,273),paper=(688,518,785,590),hair=(988,200,1082,221),vest=(1049,386,1113,420)),325:dict(desk=(62,338,221,492),grain=(247,190,448,437),arm=(748,183,812,254)),230:dict(full=(0,0,1280,720))}
def measures(im,crop):
    a=np.asarray(im.crop(crop)).astype(float)
    y=a@[.2126,.7152,.0722]
    return dict(rgb=a.mean(axis=(0,1)).round(2).tolist(),luma=round(float(y.mean()),2),p95=round(float(np.percentile(y,95)),2),texture=round(float(np.abs(np.diff(y,2,axis=0)).mean()),3),hot_pixels=int((y>170).sum()))
def compare(before,after,spec,label_prefix=""):
    rows=[]
    for group in spec.split(';'):
        label,frames=group.split(':')
        rows.extend((label,int(f)) for f in frames.split(','))
    board=Image.new('RGB',(1288,len(rows)*388),(18,18,18))
    small=Image.new('RGB',(480,len(rows)*135))
    meta={}
    for i,(group,f) in enumerate(rows):
        for j,take in enumerate([before,after]):
            source=(OLD if take=='v5' else ROOT/take)/group/f'{f:04}.png'
            record=json.loads(source.with_suffix('.json').read_text())
            assert hashlib.sha256(source.read_bytes()).hexdigest()==record['sha256']
            assert record['camera']['shutter_frames']==.5
            img=Image.open(source).convert('RGB')
            assert img.size==(1280,720)
            y=388*i
            board.paste(img.resize((640,360),Image.Resampling.LANCZOS),(648*j,y+24))
            small.paste(img.resize((240,135),Image.Resampling.LANCZOS),(240*j,135*i))
            ImageDraw.Draw(board).text((648*j+6,y+3),f'{take}    {group}   F{f}    {record["seconds"]:.2f}s',font_size=15)
            m=meta.setdefault(f'{group}_{f}',{})
            m[take]=dict(path=str(source.relative_to(BASE)),seconds=record['seconds'],samples=record['samples'],sha256=record['sha256'],areas={k:measures(img,v)for k,v in ROIS.get(f,{}).items()} if group=='frames' else {})
            if not j:ref=record
            else:
                for key in ('camera','samples','min_samples','threshold','bounces','clamp'):
                    assert ref[key]==record[key],key
    small.save(ROOT/after/f'{label_prefix}thumb.png')
    board.save(ROOT/after/f'{label_prefix}compare.png')
    (ROOT/after/f'{label_prefix}metrics.json').write_text(json.dumps(dict(rois=ROIS,frames=meta),indent=2))
if __name__=='__main__':compare(*sys.argv[1:])
