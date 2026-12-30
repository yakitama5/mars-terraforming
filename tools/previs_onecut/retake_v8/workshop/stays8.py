"""朝の露光で殻と発射塔の採用画を固定し、同じ光学条件で撮った線材の受光差だけを渡す。"""
from pathlib import Path
import sys
import time
import cv2
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import BASE, HERE, OUT, FIRST, load, write, sha
from closing8 import STAY, PROOF, BEGIN, END
from neutral8 import CONTROL
from lift8 import BOUNCE, STOP
from tube8 import centerlines, locations, heights, HOME
from review8 import candidate, original, caption
from measure8 import luma
from develop8 import proof, save, verify_v7

TRIAL = OUT/'trial'/f'{BOUNCE}-{STAY}'


def smooth(x, start, stop):
    u = np.clip((x-start)/(stop-start),0.,1.)
    return u*u*(3.-2.*u)


def receive(plate, neutral, lit, distance):
    # 線が見えていない外板、別サンプルで再露光された空と発射塔を元の原画に保つ。
    # 輝度が低いところの金属の返りと、同じ条件でも出る微小な標本差を抑える。
    footprint = smooth(distance,3.25,1.5)
    glow = smooth(np.maximum(luma(neutral),luma(lit)),77.,113.)
    delta = lit.astype('f')-neutral.astype('f')
    signal = smooth(np.max(np.abs(delta),axis=2),1.,3.)
    weight = (footprint*glow*signal)[:,:,None]
    base = plate.astype('f')
    if not np.array_equal(plate,neutral):
        # 最後の7枚は旧32標本に、対照44標本で測った減光率と増光率を適用。
        # 露光の端では元の画素に残る範囲で変える。黒や白の切り詰めを防ぐ。
        span = np.where(delta<0.,base,255.-base)
        available = np.where(delta<0.,neutral,255.-neutral.astype('f'))
        delta *= span/np.maximum(1.,available)
    output = base+delta*weight
    assert -1.e-4<=output.min()<=output.max()<=255.0001
    image = np.rint(output).astype('u1')
    assert np.array_equal(image[distance>=3.25],plate[distance>=3.25])
    return image


def save_print(take, g, pic, record):
    dst = OUT/take/f'prints/{g:04}.png'
    save(dst,pic)
    record['source'] = sha(dst)
    record['recipe'] = {s:sha(HERE/s) for s in (
            'develop8.py','window8.py','stays8.py','tube8.py','ribs_probe8.py')}
    write(dst.with_suffix('.json'),record)


def develop(f, *, commit=True):
    g = FIRST+f-1
    folder = OUT/STAY
    lit, receipt = proof(folder,f)
    row = load(folder/f'frames/{f:04}.json')
    assert row['lift8']['phase']==1.
    old = original(g)
    if f<=STOP:
        neutral, prior = candidate(BOUNCE,g)
        adopted = neutral
        take = BOUNCE
    else:
        take = CONTROL
        neutral, control = proof(OUT/take,f)
        prior = load(OUT/take/f'frames/{f:04}.json')
        assert prior['lift8']['phase']==0.
        if commit:
            save_print(take,g,neutral,control)
        adopted = old
    for key in ('camera','launch','assembly_clock','graphite','quay','room','lights',
                'samples','min_samples','threshold','shutter'):
        assert row.get(key)==prior.get(key),(f,key)
    assert row['lift8']==dict(prior['lift8'],take=STAY,phase=1.),f
    pts, distance = locations(f,row)
    same = prior['lift8']['phase']==1.
    assert same==(f<=505)
    # 最初の3枚は変更前から同じ受光。二度露光した実測を残し、上映原画を維持する。
    output = adopted if same else receive(adopted,neutral,lit,distance)
    before = heights(adopted,pts)
    after = heights(output,pts)
    experiment = heights(lit,pts)
    tower = np.s_[:,710:]
    untouched = np.all(output==adopted,axis=2)
    assert untouched[tower].all(),f
    # 閉じた3段目の胴と、2段目の継ぎ目の右にある外板の内側で実測。
    shell = []
    if f>=527:
        shell.append(untouched[182:242,632:648])
    if f>=533:
        shell.append(untouched[314:369,651:667])
    armor = sum(int((~box).sum()) for box in shell)
    assert armor==0,f
    edge = np.abs(luma(output)-luma(adopted))
    comparison = dict(F=f,G=g,control=take,before=before,direct=experiment,after=after,
        samples={name:len(val) for name,val in pts.items()},
        max_distance=float(distance[~untouched].max(initial=0.)),
        difference=int((~untouched).sum()),tower=int((~untouched[tower]).sum()),
        armor=armor,armor_pixels=sum(a.size for a in shell),
        adopted=BOUNCE if same else STAY,
        exposed=float(edge.mean()),change=float(edge.max()),
        old_lens_Y=float(luma(adopted).mean()),Y=float(luma(output).mean()),
        white=int(((output==255).all(axis=2)&~(adopted==255).all(axis=2)).sum()),
        black=int(((output==0).all(axis=2)&~(adopted==0).all(axis=2)).sum()))
    if commit:
        source = OUT/take/f'prints/{g:04}.png'
        reference = load(source.with_suffix('.json'))
        assert reference['source']==sha(source) and reference['take']==take
        receipt.update(control=take,control_sha=reference['source'],control_raw=reference['raw'],
                       control_receipt=reference['receipt'],wire=sha(HOME/f'{f:04}.npz'),
                       raw_color_mae=receipt['color_mae'],color_mae=float(cv2.absdiff(output,old).mean()),
                       added_white=int(((output==255)&(old!=255)).sum()),
                       added_black=int(((output==0)&(old!=0)).sum()))
        save_print(STAY,g,output,receipt)
    return adopted,output,comparison


def follow(f, pair, previous):
    """下段の環の同じ線分を隣の2枚で追い、移動による位置ずれを除いた明滅を測る。"""
    row = load(OUT/STAY/f'frames/{f:04}.json')
    points,_ = locations(f,row)
    uv,edge,tag,facing = centerlines(f,row)
    use = (tag[:,0]==0)&(tag[:,1]==1)&(edge[:,0,2]>=11.)&(edge[:,0,2]<=35.)
    xy = uv[use].mean(axis=1).astype('f')
    peaks = [cv2.dilate(luma(pic),np.ones((3,3),'u1')) for pic in pair]
    samples = np.stack([cv2.remap(x,xy[:,None,:],None,cv2.INTER_LINEAR).ravel() for x in peaks])
    current = dict(values=samples,local=edge[use])
    changes = {}
    if previous:
        assert np.array_equal(current['local'],previous['local'])
    for group,sign in (('near',1.),('far',-1.)):
        keep = points['rings_'+group]
        nearest = np.linalg.norm(xy[:,None,:]-keep[None,:,:],axis=2).min(axis=1)
        current[group] = (nearest<.48)&(facing[use]*sign>.55)
        if previous:
            valid = current[group]&previous[group]
            assert valid.any()
            delta = (samples-previous['values'])[:,valid]
            changes[group] = dict(n=int(valid.sum()),signed=np.median(delta,axis=1).tolist(),
                                  mean=np.mean(abs(delta),axis=1).tolist(),
                                  p90=np.percentile(abs(delta),90.,axis=1).tolist())
    return current,changes


def main():
    start = time.monotonic()
    for take in (BOUNCE,STAY,CONTROL):
        for path,signature in load(OUT/take/'settings8.json').items():
            assert sha(BASE/path)==signature,path
    TRIAL.mkdir(exist_ok=True,parents=True)
    extension = [verify_v7(f) for f in range(STOP+1,END+1)]
    write(OUT/'control_close.json',extension)
    rows, cover, strips = [],[],[]
    past = target = None
    for f in range(BEGIN,END+1):
        plate,image,row = develop(f)
        g = row['G']
        if f in PROOF:
            cover.append(np.vstack([caption(x[76:652,548:728],f'{label} G{g}')
                    for label,x in (('RunA',plate),(STAY,image))]))
        strips.append(caption(np.hstack([x[98:640,574:706] for x in (plate,image)]),f'G{g}     RunA / {STAY}'))
        pair = (plate,image)
        target,motion = follow(f,pair,target)
        if past:
            row['step'] = [float(cv2.absdiff(luma(a),luma(b)).mean()) for a,b in zip(past,pair)]
            row['tracked'] = motion
        past = pair
        rows.append(row)
        print('VERIFIED 灯り',f,row['tower'],row['after']['rings'],flush=True)
    assert cv2.imwrite(str(TRIAL/'proof.png'),np.hstack(cover))
    for i in range(0,len(rows),6):
        assert cv2.imwrite(str(TRIAL/f"strip_{rows[i]['G']}.png"),np.hstack(strips[i:i+6]))
    write(TRIAL/'full.json',dict(rows=rows,seconds=time.monotonic()-start))


if __name__=='__main__':
    main()
