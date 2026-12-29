"""1枚ごとの投入・保存・GPU実績、光源対照、稜線と海面初出を復元。"""
from source03 import *
from PIL import Image
import sys,re,numpy as np
from sheets03 import T,crop,tile,photo
from lab import plot

def capture(take):
    log=take/'still03.log'
    raw=log.read_text()
    config=read(take/'settings.json')
    preview=take.name.startswith('preview')
    size=[854,480] if preview else [1280,720]
    required=dict(blender='5.3.1',resolution=size,fps=30,shutter=.5,center='CENTER',view='AgX',light_tree=False,
                  persistent=False,oidn_gpu=True,denoise='OPENIMAGEDENOISE',device='GPU',preview=preview)
    assert all(config[k]==v for k,v in required.items())
    for name,digest in (config['inputs']|config['scripts']).items():assert sha(BASE/name)==digest,name
    settings=sha(take/'settings.json')
    captured=[]
    for block in raw.split('BEGIN_FRAME ')[1:]:
        a=block.splitlines()
        group,frame=a[0].split()
        f=int(frame)
        prefix=f'SHOT {group} {f} '
        if prefix not in block:continue
        path=take/group/f'{f:04}.png'
        data=path.with_suffix('.json')
        row=read(data)
        assert row['sha256']==sha(path) and row['settings']==settings
        assert row['global_frame']==f+1116==row['grain']
        assert row['device']=='GPU' and row['denoiser']=='OPENIMAGEDENOISE' and row['oidn_gpu']
        assert not row['light_tree'] and not row['persistent'] and row['samples']==(16 if preview else 32)
        assert row['camera']['shutter_frames']==.5
        assert abs(row['seconds']-float(block.split(prefix)[1].split()[0]))<.00051
        during=block.split(prefix)[0]
        peak=max(int(s.replace(',',''))for s in re.findall(r'Peak: ([\d,]+)',during))
        flags={}
        for key in ('Path tracing on:','Denoising on:','Type: OpenImageDenoise'):
            found=[s.split('|')[-1].strip()for s in during.splitlines()if key in s]
            assert found and ('Type:' in key or all('Apple M5 Pro' in s and '(Metal)' in s for s in found))
            flags[key]=found[0]
        with Image.open(path)as im:
            assert list(im.size)==size
            im.verify()
        captured.append(dict(group=group,f=f,sha256=row['sha256'],metadata_sha=sha(data),G=f+1116,flags=flags,
                             seconds=row['seconds'],peak_bytes=peak,settings=settings))
    assert len(captured)==len(list(take.glob('*/*.json')) if not (take/'qa').exists() else [p for p in take.glob('*/*.json')if p.stem.isdigit()])
    assert len({(r['group'],r['f'])for r in captured})==len(captured)
    shots=[r for r in captured if r['group']=='frames']
    y=[r['seconds']for r in shots]
    summary=dict(recorded=len(captured),shots=len(shots),unique=len({q['sha256']for q in shots}),
        peak_bytes=max(r['peak_bytes']for r in captured),mean_seconds=np.mean(y),elapsed_seconds=sum(y),total_seconds=sum(r['seconds']for r in captured),
        seconds_by_cut={k:np.mean([r['seconds']for r in shots if a<=r['f']<=b])for k,a,b in [(11,1,97),(12,98,195),(13,196,300)]},
        representatives={r['f']:r['seconds']for r in shots if r['f'] in (0,3,55,124,240,300)})
    assert summary['shots']==summary['unique']
    dump(take/'qa/capture.json',dict(summary=summary,log=sha(log),settings=settings,records=captured))
    print('CAPTURE',summary)

def rgb(path):
    with Image.open(path)as img:return np.asarray(img.convert('RGB'),dtype='f')

Y=np.array([.2126,.7152,.0722],'f')
def compare(take):
    pairs=[]
    for group in ('no_ground','ground','no_sea','repeat','no_extra'):
        for p in sorted((take/group).glob('*.png')):
            pairs.append((group,int(p.stem),p))
    pairs.append(('S2',0,PAST/'frames/0756.png'))
    result=[]
    for group,f,p in pairs:
        image=take/f'frames/{f:04}.png'
        d=rgb(image)-rgb(p)
        y=d@Y
        err=abs(y)
        cell=y.reshape(18,40,32,40).mean(axis=(1,3))
        result.append(dict(group=group,frame=f,reference=sha(p),new=sha(image),
           RGB_MAE=float(abs(d).mean()),Y_bias=float(y.mean()),Y_median=float(np.median(y)),RGB_bias=d.mean(axis=(0,1)).tolist(),
           peak40=float(abs(cell).max()),peak40_bottom=float(abs(cell[-1]).max()),Y_bottom=float(err[-32:].mean()),
           over5=int((err>5).sum()),bottom_over5=int((err[-32:]>5).sum()),Y_max=float(err.max()),Y_p999=float(np.quantile(err,.999))))
    dump(take/'qa/differences.json',result)
    for r in result:print('DIFF',r['group'],r['frame'],*[round(r[k],5)for k in ('RGB_MAE','Y_bias','peak40','Y_bottom','bottom_over5','over5')])
    return result

def subjects(take):
    rows=[]
    for p in sorted((take/'frames').glob('*.png')):
        f=int(p.stem)
        if f>102:continue
        im=photo(take,f)
        y=np.asarray(im,'f')@Y
        center=T[f]['cast']['prey']['tripo::Spine_4']
        torso=np.add(center,[-23,17])
        if 0<=torso[1]<720:
            box=np.asarray(crop(im,torso,46,30),'f')@Y
            coat=np.quantile(box,[.01,.1,.5,.9,.99]).tolist()
        else:coat=None
        bright=(y[:,140:600]>225)
        rows.append(dict(f=f,full=float(y.mean()),percentiles=np.quantile(y,[.01,.5,.99]).tolist(),
               torso_center=torso.tolist(),torso=coat,left_white=int(bright.sum()),left_hot_row=int(bright.sum(axis=1).max()),
               left_peak=float(y[:,140:600].max())))
    dump(take/'qa/dusk.json',rows)
    t=[r['f']for r in rows if r['torso']]
    plot(take/'qa/dusk_curve.png','薄暮　全体と胴近傍の階調、月と重ならない左の高輝度',t,[
        ('Y',{'full':[r['full']for r in rows if r['torso']]}),
        ('Y',{k:[r['torso'][i]for r in rows if r['torso']] for k,i in [('coat p10',1),('p50',2),('p90',3)]}),
        ('px',{'hot row':[r['left_hot_row']for r in rows if r['torso']]})])

if __name__=='__main__':
    take=CACHE/sys.argv[1]
    (take/'qa').mkdir(exist_ok=True)
    capture(take)
    compare(take)
    subjects(take)
