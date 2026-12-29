"""同時刻の v3、静止01、再撮影を並べる。デコード前の原画専用。"""
import json
from check import ROOT, QA, V3, load, crop, luma, grid, save, Image, np


def track():
    earlier = ROOT.parent/'still01'
    legacy = V3/'scene01_720p30_mb_v3'
    old = {r['frame']:r for r in json.loads((legacy/'camera.json').read_text())['rows']}
    triplets = []
    for n in range(300,361):
        a,b = np.rint(np.mean(old[n]['bounds'],axis=0)*[1280,720]).astype(int)
        v3 = crop(Image.open(legacy/f'{n:04}.png'),a,b,44,22)
        initial = crop(Image.open(earlier/f'keys/{n:04}.png'),451,468,44,22)
        new = crop(load(n),451,468,44,22)
        strip = Image.new('RGB',(134,22))
        for i,im in enumerate((v3,initial,new)):
            strip.paste(im,(i*45,0))
        triplets.append((f'F{n}    v3                01                02',strip))
    for i in range(0,61,21):
        grid(f'retakes{300+i}.png',triplets[i:i+21],3,(402,66))


def ranges(folder):
    data = json.loads((folder/'qa/projection.json').read_text())
    stats = {}
    for start,end in ((300,315),(316,331),(332,345),(346,360)):
        sub = [r for r in data if start<=r['frame']<=end]
        result = {}
        for key in ('total','maximum','noise_max','control_adjacent','adjacent'):
            values = [(r[key],r['frame']) for r in sub if key in r]
            result[key] = dict(min=min(values),max=max(values),mean=np.mean([v for v,n in values]))
        for key in ('total','maximum'):
            vals = [r[key] for r in sub]
            result[key]['largest_rise'] = max((v-vals[i-1],start+i) for i,v in enumerate(vals) if i)
        stats[f'{start}-{end}'] = result
    return stats


def boundary():
    previous = [load(n) for n in range(346,361)]
    reference = [Image.open(V3/f'scene02_720p30_mb_v3/{n:04}.png').convert('RGB') for n in range(1,16)]
    images = previous+reference
    labels = [f'v4 S1 F{n}' for n in range(346,361)]+[f'v3 S2 F{n} (reference)' for n in range(1,16)]
    grid('cut_reference.jpg',list(zip(labels,images)),5,(320,180))
    grid('cut_reference_crop.png',[(s,crop(im,451,468,42,21)) for s,im in zip(labels,images)],5,(252,126))
    values = []
    for i,(label,image) in enumerate(zip(labels,images)):
        arr = luma(image)
        sample = luma(crop(image,451,468,18,12))
        entry = dict(label=label,mean=arr.mean(),peak=sample.max(),local_mean=sample.mean())
        if i:
            entry['mae'] = abs(arr-last).mean()
            entry['local_mae'] = abs(sample-last_sample).mean()
        values.append(entry)
        last,last_sample = arr,sample
    save('reference.json', values)


if __name__=='__main__':
    track()
    save('variation.json',{d.name:ranges(d) for d in (ROOT.parent/'still01',ROOT)})
    boundary()
    grid('issue.png',[(n,crop(load(n),451,468,18,12)) for n in range(316,332)],4,(180,120))
    grid('sampling.png',[(n,crop(load(n),464,456,36,18)) for n in range(245,269)],4,(252,126))
