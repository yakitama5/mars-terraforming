"""承認された試写の時刻、画角と表示像を本番に照合する。"""
from receipt03 import *
from screen03 import Image, luma, plot, np

def compare(take):
    trial=TRIAL/'qa/checksums.json'
    assert sha(trial)==read(TRIAL/'qa/validation.json')['files'][str(trial.relative_to(BASE))]
    rows=[]
    for i,r in enumerate(read(trial)):
        f=i+1
        p=TRIAL/f'frames/{f:04}.json'
        assert sha(p)==r['metadata'] and r['G']==1116+f and r['F']==f
        a,b=read(take/f'frames/{f:04}.json'),read(p)
        for k in ['camera_world','fov_x_rad','shutter_frames','global_time_s','lens_mm']:
            assert a['camera'][k]==b['camera'][k],(f,k)
        for k in ('grass','sea','lamps','grain'):
            assert a[k]==b[k],(f,k)
        for k,v in (b['sky'] or {}).items():
            assert a['sky'][k]==v,(f,k)
        delta=abs(a['camera']['fov_y_rad']-b['camera']['fov_y_rad'])
        assert delta<1e-6
        row=dict(f=f,vertical_rad=delta)
        for layer,index,field in [('frames',f,'source'),('decoded',i,'decoded')]:
            name=f'{layer}/{index:04}.png'
            assert sha(TRIAL/name)==r[field]
            y=luma(Image.open(TRIAL/name).convert('RGB'))
            d=luma(Image.open(take/name).convert('RGB').resize((854,480),Image.Resampling.LANCZOS))-y
            row[layer]=dict(mae=float(abs(d).mean()),bias=float(d.mean()))
        rows.append(row)
    assert len(rows)==300
    curves={k:{j:[r[j][k]for r in rows]for j in ('frames','decoded')}for k in ('mae','bias')}
    summary={k:{j:dict(mean=float(np.mean(x)),maxabs=float(np.max(np.abs(x))),f=int(np.argmax(np.abs(x))+1))
                   for j,x in c.items()}for k,c in curves.items()}
    summary['vertical_rad']=max(r['vertical_rad']for r in rows)
    print(summary)
    dump(take/'qa/trial.json',dict(summary=summary,rows=rows,source=sha(trial)))
    plot(take/'qa/trial.png','本番を854×480に縮小した輝度と同時刻の試写の差',np.arange(1,301),list(curves.items()),[26,55,98,124,196,285])

if __name__=='__main__':
    compare(DEST)
