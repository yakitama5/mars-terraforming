"""原画と復号の全時刻を静止02・試写と比較し、船の投影中心を追って局所輝度を記録する。"""
import hashlib
from PIL import ImageDraw

from check import grid, save, luma, frames, crop, font, Image, np, json
from screen import ROOT, QA, frame, still, strip, prior, metrics, digest, report


def tracking(im,n):
    x,y = (np.mean(frames[n]['bounds'],axis=0)*im.size).astype(int)
    region = luma(im.crop((x-2,y-2,x+3,y+3)))
    peak = region[1:4,1:4].max()
    return dict(center=[int(x),int(y)],peak=peak,background=np.median(region),contrast=peak-np.median(region))


def chart(tracks):
    chart = Image.new('RGB',(1200,774),'#10141c')
    draw = ImageDraw.Draw(chart)
    for j,(start,end) in enumerate([(246,266),(267,299),(300,360)]):
        top = 258*j
        colors = {'preview':'#eec271','source':'#77c8ff','decoded':'#ff7575'}
        draw.text((18,top+6),'3x3 peak minus 5x5 median  (0–255)',font=font,fill='white')
        subset = [row for row in tracks if start<=row['frame']<=end]
        maximum = max(1,max(abs(row[k]['contrast']) for k in colors for row in subset))
        maximum = int(np.ceil(maximum/10)*10)
        def x(n):
            return 60+(n-start)*1100/(end-start)
        def y(level):
            return top+216-level*176/maximum
        for level in [0,maximum/2,maximum]:
            draw.text((7,y(level)-5),str(round(level)),font=font,fill='white')
            draw.line((60,y(level),1160,y(level)),fill='#424f64')
        for f in range(start,end+1,2 if start<300 else 5):
            draw.text((x(f)-12,top+224),str(f),font=font,fill='white')
        for i,(key,color) in enumerate(colors.items()):
            draw.text((740+130*i,top+6),key,font=font,fill=color)
            draw.line([(x(r['frame']),y(r[key]['contrast'])) for r in subset],width=2,fill=color)
    chart.save(QA/'tracking.png')


def measure():
    motion = json.loads((__import__('pathlib').Path(__file__).parent/'review.json').read_text())['motion'][-1]
    preview = ROOT.parent/motion['take']
    assert digest(ROOT.parent/motion['movie'])==motion['sha256']
    assert digest(preview/'camera.json')==digest(ROOT/'camera.json')==digest(prior/'camera.json')
    preview_frames = json.loads((preview/'qa/decoded.json').read_text())
    tracks,maes,tiles = [],[],[]
    for n in range(1,361):
        old = Image.open(preview/f'decoded/{n-1:04}.png').convert('RGB')
        assert hashlib.sha256(old.tobytes()).hexdigest()==preview_frames[n-1]['rgb_sha256']
        src,out = still(n),frame(n)
        assert hashlib.sha256(out.tobytes()).hexdigest()==metrics[n-1]['rgb_sha256']
        down = out.resize(old.size,Image.Resampling.LANCZOS)
        err = np.abs(luma(old)-luma(down))
        row = dict(frame=n,decoded=n-1,preview_mae=err.mean(),preview_max=err.max())
        path = prior/f'keys/{n:04}.png'
        if path.exists():
            diff = np.abs(luma(Image.open(path))-luma(src))
            row.update(still_mae=diff.mean(),still_max=diff.max())
        maes.append(row)
        if n<246:
            continue
        data = dict(frame=n,decoded_index=n-1,preview=tracking(old,n),source=tracking(src,n),decoded=tracking(out,n))
        if n>=300:
            path = prior/f'control/{n:04}.png'
            control = Image.open(path)
            a,b = [luma(crop(im,451,468,18,12)) for im in (src,control)]
            data.update(control_abs_sum=abs(a-b).sum(),control_max=abs(a-b).max())
        tracks.append(data)
        x,y = data['source']['center']
        tile = strip(*[crop(im,x,y,24,12) for im in (old.resize(src.size,Image.Resampling.NEAREST),src,out)])
        tiles.append((f"F{n}     {data['source']['contrast']:.1f}    {data['decoded']['contrast']:.1f}",tile))
    for i in range(0,len(tiles),24):
        grid(f'tracked{246+i}.png',tiles[i:i+24],3,(370,60))
    chart(tracks)
    save('tracking.json',tracks)
    save('crosscheck.json',maes)
    summary = {}
    for start,end in [(246,254),(255,266),(267,299),(300,315),(316,331),(332,345),(346,360)]:
        group = [r for r in tracks if start<=r['frame']<=end]
        section = {}
        for key in ('source','decoded','preview'):
            series = [(r[key]['contrast'],r['frame']) for r in group]
            diff = [(v-series[i-1][0],n) for i,(v,n) in enumerate(series) if i]
            section[key] = dict(minimum=min(series),maximum=max(series),rise=max(diff),fall=min(diff))
        summary[f'{start}-{end}'] = section
    capture = json.loads((QA/'capture.json').read_text())
    timings = [row['seconds'] for row in capture['frames']]
    result = dict(segments=summary,frames=len(timings),mean_s=np.mean(timings),sum_s=sum(timings),
                  median_s=np.median(timings),p95_s=np.percentile(timings,95),range_s=[min(timings),max(timings)],
                  prior_count=sum('still_mae' in row for row in maes),
                  still_mae=np.mean([row['still_mae'] for row in maes if 'still_mae' in row]),
                  preview_mae=np.mean([row['preview_mae'] for row in maes]),
                  mp4_sha256=report['sha256'],camera_sha256=digest(ROOT/'camera.json'))
    save('assessment.json',result)
    print('QA',result['mean_s'],result['still_mae'],result['preview_mae'],summary['316-331']['decoded'],summary['346-360']['decoded'])


if __name__=='__main__':
    measure()
