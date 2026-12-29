"""左右の同じ原画を原寸で配置する。フレーム番号は Scene 2 ローカルの1始まり。"""
import hashlib
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]/'assets'
DEST=ROOT/'v6_retake_assets/scene02'
REF=ROOT/'v5_retake_assets/scene02'


def read(path):
    return json.loads(path.read_text())


def compare(after,frames,before='v5',label='comparison'):
    take=DEST/after
    cfg=read(take/'settings.json')
    out=take/'qa'
    out.mkdir(exist_ok=True)
    records=[]
    for n in map(int,frames.split(',')):
        original=DEST/before
        if before=='v5':
            original=REF/(('windPreview01' if cfg['preview'] else 'windMaster01') if 602<=n<=626 else
                          ('preview01' if cfg['preview'] else 'final01'))
        base=read(original/'settings.json')
        assert all(cfg[k]==base[k] for k in cfg if k!='scripts')
        images=[]
        coords=[]
        row=dict(frame=n,settings=cfg)
        for source,caption in [(original,before),(take,after)]:
            png=source/f'frames/{n:04}.png'
            meta=read(png.with_suffix('.json'))
            assert meta['sha256']==hashlib.sha256(png.read_bytes()).hexdigest()
            assert meta['frame']==n
            assert meta['settings']==hashlib.sha256((source/'settings.json').read_bytes()).hexdigest()
            coords.append((meta['actual_frame'],meta['camera']))
            assert abs(meta['actual_frame']-meta['source'])<1.e-4
            row[caption]=dict(path=str(png.relative_to(ROOT)),sha256=meta['sha256'],seconds=meta['seconds'])
            images.append(Image.open(png).convert('RGB'))
        assert coords[0][0]==coords[1][0]
        row['camera_equal']=coords[0][1]==coords[1][1]
        # 旧追走の画と投擲を組んだ画の額縁を比較する。照明の比較は
        # 同一カメラのgrip06/07（nails・reach）の方で行う。
        if (before,after,label)==('sun09','grip07','unified'):
            assert row['camera_equal']==(n==541)
            row['composition_only']=not row['camera_equal']
            row['lens_mm']=[c['lens_mm'] for _,c in coords]
        elif after.startswith(('sun','grip')):assert row['camera_equal']
        w,h=images[0].size
        assert images[1].size==(w,h)
        page=Image.new('RGB',(2*w+4,h+42),'#111923')
        pen=ImageDraw.Draw(page)
        for i,(im,tag) in enumerate(zip(images,(before,after))):
            x=i*(w+4)
            page.paste(im,(x,42))
            note='   [camera path]' if row.get('composition_only') else ''
            pen.text((x+14,10),f'F{n:03}    {tag}    {w} x {h}    {cfg["samples"]} spp    MB 0.5    Metal / OIDN'+note,
                     font=ImageFont.load_default(size=16),fill='#e8dfc5')
        page.save(out/f'{label}-{n:04}.png')
        records.append(row)
        if len(records)==1:
            cols=min(3,len(frames.split(',')))
            sheet=Image.new('RGB',(cols*490,((len(frames.split(','))+cols-1)//cols)*160),'#111923')
        j=len(records)-1
        sheet.paste(page.crop((0,42,page.width,page.height)).resize((488,137),Image.Resampling.LANCZOS),((j%cols)*490,160*(j//cols)+20))
        ImageDraw.Draw(sheet).text(((j%cols)*490,160*(j//cols)),f'F{n}     {before}',fill='white',font=ImageFont.load_default(size=14))
        ImageDraw.Draw(sheet).text(((j%cols)*490+246,160*(j//cols)),f'F{n}     {after}',fill='#e8dfc5',font=ImageFont.load_default(size=14))
    sheet.save(out/f'{label}.png')
    (out/f'{label}.json').write_text(json.dumps(records,indent=2))


if __name__=='__main__':compare(*sys.argv[1:])
