"""試写と原画を同じ時刻で並べ、終盤の小さい移動体の輝度を検査する。"""
import hashlib
import subprocess
import sys
import time
from check import ROOT, QA, V3, grid, crop, save, luma, Image, np, json

sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[1]))
from movie import FFMPEG, digest

report = json.loads((ROOT/'movie.json').read_text())
movie = ROOT/report['mp4']
assert digest(movie)==report['sha256']
metrics = json.loads((QA/'decoded.json').read_text())
w,h = report['size']
tail = (round(w*451/1280),round(h*468/720))
prior = ROOT.parent/'still02'
decoded = ROOT/'decoded'
decoded.mkdir(exist_ok=True)


def still(n):
    return Image.open(ROOT/f'frames/{n:04}.png').convert('RGB')


def frame(n):
    return Image.open(decoded/f'{n-1:04}.png').convert('RGB')


def strip(*images):
    a,b = images[0].size
    out = Image.new('RGB',((a+1)*len(images)-1,b))
    for j,img in enumerate(images):
        out.paste(img,((a+1)*j,0))
    return out


def run_real_time():
    # PNG の保存時間で再生が遅れないよう、等速照合と保存を分離する。
    subprocess.run([*FFMPEG,'-i',movie,'-fps_mode','passthrough','-pix_fmt','rgb24',
                    '-compression_level','1','-start_number','0',decoded/'%04d.png'],check=True)
    t = time.monotonic()
    with subprocess.Popen([*FFMPEG,'-re','-i',movie,'-fps_mode','passthrough',
                         '-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE) as proc:
        for k,row in enumerate(metrics):
            rgb = proc.stdout.read(w*h*3)
            assert hashlib.sha256(rgb).hexdigest()==row['rgb_sha256']
            assert frame(k+1).tobytes()==rgb
        assert not proc.stdout.read(1)
    assert proc.returncode==0
    return time.monotonic()-t


def sequence():
    for start in range(1,361,30):
        grid(f'sequence{start:03}.jpg',[(f'F{n} / k{n-1}',frame(n)) for n in range(start,start+30)],5,(320,180))
    # 拡大の左は原画、右は復号。
    for name,start,end,x,y,dx,dy,size,columns in [
            ('limb',226,246,450,459,132,76,(450,128),3),
            ('sampling',246,266,466,455,44,20,(445,100),3),
            ('pre_tail',267,299,458,464,38,18,(385,90),3)]:
        items = []
        for n in range(start,end+1):
            pair = strip(*[crop(im,round(x*w/1280),round(y*h/720),dx,dy)
                           for im in (still(n),frame(n))])
            items.append((f'F{n} / k{n-1}',pair))
        grid(name+'.png',items,columns,size)
    for name,ns in [('opening',[1,5,9,12,15,18,22,26,42,55]),('entry',[56,61,65,72,85,100,115,132,145,160]),
                    ('turn',[175,196,210,225,235,239,245,254,255,270]),
                    ('title',[280,290,300,316,319,323,331,345,355,360])]:
        grid(name+'.jpg',[(f'F{n} / k{n-1}',strip(still(n),frame(n))) for n in ns],2,(768,216))


def tail_scan():
    values,tiles = [],[]
    for n in range(300,361):
        src,video = [crop(im,*tail,14,10) for im in (still(n),frame(n))]
        guide = crop(Image.open(prior/f'keys/{n:04}.png').resize((w,h),Image.Resampling.BOX),*tail,14,10)
        a,b = luma(src),luma(video)
        entry = dict(frame=n,decoded=n-1,source_peak=a.max(),decoded_peak=b.max(),source_mean=a.mean(),
                     decoded_mean=b.mean(),source_contrast=a.max()-np.median(a),decoded_contrast=b.max()-np.median(b),
                     mae=abs(a-b).mean(),error_peak=abs(a-b).max())
        if values:
            entry.update(source_rise=a.max()-values[-1]['source_peak'],decoded_rise=b.max()-values[-1]['decoded_peak'],
                         source_adjacent=abs(a-prev_a).sum(),decoded_adjacent=abs(b-prev_b).sum())
        values.append(entry)
        prev_a,prev_b = a,b
        tiles.append((f'F{n} / k{n-1}     {a.max():4.1f}     {b.max():4.1f}',strip(guide,src,video)))
    for i in range(0,61,21):
        grid(f'tail{i+300}.png',tiles[i:i+21],3,(352,80))
    save('tail.json',values)
    groups = {}
    for start,end in [(300,315),(316,331),(332,345),(346,360)]:
        sub = [r for r in values if start<=r['frame']<=end]
        groups[str(start)] = {key: [min((r[key],r['frame']) for r in sub if key in r),
                                      max((r[key],r['frame']) for r in sub if key in r)]
                              for key in ['source_peak','decoded_peak','source_rise','decoded_rise','decoded_contrast']}
    return groups


def reference():
    # v3 S2 冒頭を映像の比較用に使う。現版の接続とは区別する。
    movie3 = V3/'scene02_720p30_mb_v3.mp4'
    raw = subprocess.check_output([*FFMPEG,'-i',movie3,'-frames:v','15','-vf',f'scale={w}:{h}',
                                   '-pix_fmt','rgb24','-f','rawvideo','-'])
    size = w*h*3
    assert len(raw)==15*size
    refs = [Image.frombytes('RGB',(w,h),raw[k*size:(k+1)*size]) for k in range(15)]
    images = [(f'v4 F{n}',frame(n)) for n in range(346,361)]+[(f'v3 S2 F{k+1}',im) for k,im in enumerate(refs)]
    grid('reference.jpg',images,5,(320,180))
    grid('reference_crop.png',[(name,crop(im,*tail,32,16)) for name,im in images],5,(224,112))
    return dict(reference=movie3.name,sha256=digest(movie3),
                mae=abs(luma(frame(360))-luma(refs[0])).mean(),
                local_mae=abs(luma(crop(frame(360),*tail,14,10))-luma(crop(refs[0],*tail,14,10))).mean())


if __name__=='__main__':
    elapsed = run_real_time()
    sequence()
    groups = tail_scan()
    ref = reference()
    save('screen.json',dict(mp4=report['sha256'],decoded_count=len(metrics),realtime_decode_s=elapsed,
                            center=tail,window=[14,10],groups=groups,reference=ref))
