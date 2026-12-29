"""通し復号から抽出した境界可逆動画、同時刻・隣接差、31画の同動作比較。"""
from fractions import Fraction
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from assemble import (A, ROOT, SRC, FINAL, VIDEO, PROBE, COUNTS, SIZE, COLOR,
                      blocks, run, read, save, sha, digest, trial, png, take)

OLD = ROOT/'assets/v2_gallery_models/_pipeline_runs/v3'
BOARDS = ROOT.parents[1]/'docs/opening-previs/storyboard-v5/frames'
# 各画の主題が読める時刻。旧版と新版を同じ動作に合わせ、長さ比で伸縮しない。
PAIRS = [
    [(48,48),(117,117),(236,236),(356,356)],
    [(110,110),(170,170),(421,421),(565,565),(686,699),(716,752)],
    [(44,55),(188,124),(355,264)],
    [(115,115),(187,196),(323,307),(512,510),(650,609)],
    [(31,19),(175,109),(258,170),(315,217)],
    [(32,53),(103,98),(222,246)],
    [(115,70),(220,175),(257,220),(339,332),(455,443),(540,508)]]
ACCENT = '#ffc383'
BG = '#10141a'


def font(size):
    return ImageFont.truetype(str(next(Path('/System/Library/Fonts').glob('ヒ*角* W4.ttc'))),size)


def still(blob):
    return Image.frombytes('RGB',(1280,720),blob)


def zero(i):
    if i==1:
        return A/'scene02/shared06/keys/0000.png'
    if i==2:
        return take(3)/'zero/0000.png'
    return png(i+1,0)


def frame_delta(left,right):
    a,b = [np.asarray(im,dtype=np.float32) for im in (left,right)]
    assert a.shape==b.shape==(720,1280,3)
    luma = np.array([.2126,.7152,.0722],dtype=np.float32)
    return dict(y=float(np.abs((b-a)@luma).mean()),rgb=float(np.abs(b-a).mean()),
                bias=(b-a).mean(axis=(0,1),dtype=np.float64).tolist(),
                maximum=int(np.max(np.abs(b-a))))


def get_cuts(out):
    prior = read(ROOT/'v3/master/review.json')
    v3 = OLD/prior['mp4']
    assert prior['sha256']==sha(v3)
    meta = OLD/'master/verification.json'
    assert prior['proof']['verification']==sha(meta)
    index = read(out/'frames.json')
    board = []
    for i,(pairs,scene) in enumerate(zip(PAIRS,read(meta)['scenes'],strict=True),1):
        for fo,f in pairs:
            k = len(board)+1
            ref, = BOARDS.glob(f'{k:02}_*.jpg')
            board.append(dict(cut=k,scene=i,v3_F=fo,v3_G=scene['start_frame']+fo-1,F=f,
                              G=sum(COUNTS[:i-1])+f,ref=ref.name,ref_sha=sha(ref)))
    assert len(board)==31
    for version,film,n in [('v3',v3,3388),('v4',FINAL,3235)]:
        by_g = {x['v3_G' if version=='v3' else 'G']:x for x in board}
        for g,rgb in enumerate(blocks(film,'rgb24',n),1):
            if g not in by_g:
                continue
            item = by_g[g]
            if version=='v4':
                assert digest(rgb)==index[g-1]['rgb_sha256']
            full = out/f"cut{item['cut']:02}_{version}.png"
            still(rgb).save(full,compress_level=2)
            item[version]=full.name
            item[version+'_sha']=sha(full)
    for page,start in enumerate(range(0,31,8),1):
        rows = board[start:start+8]
        sheet = Image.new('RGB',(780,56+172*len(rows)),BG)
        draw = ImageDraw.Draw(sheet)
        for j,label in enumerate(('絵コンテ  v5','前作  v3','通し本編  v4')):
            draw.text((16+256*j,13),label,font=font(17),fill=ACCENT)
        for line,r in enumerate(rows):
            y = 50+172*line
            for j,path in enumerate((BOARDS/r['ref'],out/r['v3'],out/r['v4'])):
                image = Image.open(path).convert('RGB')
                sheet.paste(image.resize((240,135),Image.Resampling.LANCZOS),(16+256*j,y))
            draw.text((16,y+140),f"CUT {r['cut']:02}   S{r['scene']}",font=font(15),fill='#c0c8d4')
            for j,g,f in [(1,r['v3_G'],r['v3_F']),(2,r['G'],r['F'])]:
                draw.text((16+256*j,y+140),f'G{g:04}   F{f:03}',font=font(15),fill=ACCENT if j==2 else 'white')
        sheet.save(out/f'cuts{page}.png')
    save(out/'cuts.json',dict(v3=prior['sha256'],v4=sha(FINAL),cuts=board))


def clip(out,i,raw,images,rows):
    name = f'{i}{i+1}'
    b = sum(COUNTS[:i])
    folder = out/name
    folder.mkdir(exist_ok=True)
    file = folder/'boundary.mp4'
    import subprocess
    cmd = [*VIDEO,'-y','-f','rawvideo','-s','1280x720','-framerate','30','-pix_fmt','yuv420p',
           '-i','pipe:0','-fps_mode','passthrough','-color_range','tv','-colorspace','bt709',
           '-color_primaries','bt709','-color_trc','iec61966-2-1','-vf','setsar=1,setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709','-an',
           '-c:v','libx264','-preset','fast','-crf','0','-movflags','+faststart',file]
    subprocess.run(cmd,check=True,input=b''.join(raw))
    meta = json.loads(run([PROBE,'-v','error','-of','json','-show_streams','-show_frames',file]))
    stream, = meta['streams']
    assert COLOR.items() <= stream.items() and stream['avg_frame_rate']=='30/1'
    assert Fraction(stream['time_base'])*stream['duration_ts']==1
    assert stream['sample_aspect_ratio']=='1:1' and stream['pix_fmt']=='yuv420p'
    for k,(src,test,info) in enumerate(zip(raw,blocks(file,'yuv420p',30),meta['frames'],strict=True)):
        assert src==test and info['pts']*Fraction(stream['time_base'])==Fraction(k,30)
        assert digest(test)==rows[k]['yuv_sha256']
    sheet = Image.new('RGB',(1280,1056),BG)
    draw = ImageDraw.Draw(sheet)
    result = []
    original = None
    for j,(im,r) in enumerate(zip(images,rows,strict=True)):
        g,f,s = r['G'],r['frame'],r['scene']
        src = Image.open(png(s,f)).convert('RGB')
        x,y = 8+(j%5)*256,8+(j//5)*175
        if j in (14,15):
            draw.rectangle((x-3,y-3,x+242,y+137),outline=ACCENT,width=2)
        sheet.paste(im.resize((240,135),Image.Resampling.LANCZOS),(x,y))
        label = f'G{g:04}   S{s} F{f:03}'
        draw.text((x,y+141),label,font=font(16),fill=ACCENT if j in (14,15) else 'white')
        im.save(folder/f'G{g}.png',compress_level=1)
        entry = dict(G=g,F=f,scene=s,local_pts=f'{j}/30',master_pts=r['global_pts'],
                     yuv_sha256=r['yuv_sha256'],rgb_sha256=r['rgb_sha256'],source=r['source'])
        if original is not None:
            entry.update(original=frame_delta(original,src),decoded=frame_delta(images[j-1],im))
        result.append(entry)
        original = src
    sheet.save(folder/'grid.png')
    z = zero(i)
    assert sha(z)==read(z.with_suffix('.json'))['sha256']
    first = Image.open(z).convert('RGB')
    last = Image.open(png(i,COUNTS[i-1])).convert('RGB')
    assert last.size==first.size
    save(folder/'clip.json',dict(file=file.name,sha256=sha(file),master=sha(FINAL),command=cmd,
         start=b-14,end=b+15,zero=str(z.relative_to(A)),zero_sha256=sha(z),
         same_time=frame_delta(last,first),stream=stream,frames=result))
    print(name,sha(file),result[15]['decoded'],flush=True)


def edges(out):
    rows = read(out/'frames.json')
    assert read(out/'assembly.json')['sha256']==sha(FINAL)
    selected = {sum(COUNTS[:i])+offset for i in range(1,7) for offset in range(-14,16)}
    raw = {}
    for g,data in enumerate(blocks(FINAL,'yuv420p',3235),1):
        if g in selected:
            raw[g]=data
    images = {}
    for g,data in enumerate(blocks(FINAL,'rgb24',3235),1):
        if g in selected:
            assert digest(data)==rows[g-1]['rgb_sha256']
            images[g]=still(data)
    for i in range(1,7):
        b = sum(COUNTS[:i])
        seq = range(b-14,b+16)
        clip(out,i,[raw[g]for g in seq],[images[g]for g in seq],rows[b-15:b+15])


if __name__=='__main__':
    out = trial()
    edges(out)
    get_cuts(out)
