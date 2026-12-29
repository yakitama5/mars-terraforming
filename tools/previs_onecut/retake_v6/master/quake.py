"""Scene 2。三脚固定と鉛直の入力を全時刻で照合し、復号画面の遠景と草で上下動を別に測る。"""
from timeline import *
from gates import book
from registration import measure_vertical
import numpy as np

def stable(path):
    shots=read(path/'steps.json')
    a,b=shots['fixed_range']
    assert (a,b)==(390.75,545.25)
    values=[r for r in read(path/'trajectory.json')['rows'] if a<=r['frame']<=b]
    assert len(values)==shots['samples']==1237
    assert len({(*r['position'][:2],*r['quaternion'],r['lens'])for r in values})==1
    keys={r['frame']:r for r in values}
    dz=lambda f: float(keys[f]['position'][2]-values[0]['position'][2])*1000.
    sequence=shots['frames']
    assert all(dz(r['frame'])==0. for r in values if not any(0<r['frame']-j<15 for j in sequence))
    rows=[]
    for f,amplitude in zip(sequence,shots['amplitude_mm'],strict=True):
        row=dict(F=f,G=HEAD[1]+f,seconds=(HEAD[1]+f-1)/FPS,sample=(HEAD[1]+f-1)*(SR//FPS),
                 request_mm=amplitude,observed_mm=-dz(f+1))
        assert abs(row['observed_mm']-amplitude)<.002
        rows.append(row)
    assert (np.diff(sequence,2)<0).all()
    assert (np.diff([r['observed_mm'] for r in rows])>0).all()
    return rows

def registration(a,b):
    h,w=a.shape
    result={}
    for zone,t in [('horizon',.05),('mid',.52),('ground',.65),('near',.80)]:
        dx,dy,score=measure_vertical(a,b,(round(.01*w),round(t*h),round(.25*w),round(.17*h)))
        result[zone]=dict(x_px=dx,y_px=dy,confidence=float(score))
    return result

def scout():
    report={}
    for take in ('oat08','lens01'):
        folder=OUT/'scene02'/take
        rows=stable(folder)
        for r in rows:
            f=r['F']
            if not all((folder/f'frames/{i:04}.png').exists()for i in [f,f+1]):continue
            pair=[cv2.imread(str(folder/f'frames/{i:04}.png'),0)for i in [f,f+1]]
            r.update(shake=registration(*pair))
        report[take]=rows
    dump(OUT/'master_tests/camera_response.json',report)
    return report

def film_check(stage,index):
    root=book(stage,index)
    meta=read(root/'encoded.json')
    movie=BASE/meta['file']
    assert sha(movie)==meta['sha256']
    idx=read(HERE/'shots.json')['2'][stage]
    folder=OUT/'scene02'/f'{"preview" if stage=="B" else "master"}V6_{idx:02}'
    rows=stable(folder)
    stream=cv2.VideoCapture(str(movie),cv2.CAP_FFMPEG)
    assert stream.isOpened()
    start,stop=rows[0]['G']-1,rows[-1]['G']+3
    frames={}
    for i in range(1,stop+1):
        assert stream.grab()
        if i>=start:
            ok,im=stream.retrieve()
            assert ok
            frames[i]=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    stream.release()
    for r in rows:
        i=r['G']
        r.update(shake=registration(frames[i],frames[i+1]),
                 reversal=registration(frames[i+1],frames[i+3]))
        print(r['F'],round(r['observed_mm'],4),*(round(z['y_px'],2)for z in r['shake'].values()))
    dump(root/'shake.json',dict(movie=meta['sha256'],samples=1237,events=rows,
        method='カメラの姿勢・XY・焦点距離はキーを検査。復号画像には風、草の変形、被写体移動、露光の影響を含む。'))
    from impact_sync import check_impacts
    audio=read(OUT/'sound/audio.json')
    dump(root/'impacts.json',dict(video=meta['sha256'],audio=audio['sha256'],
        events=check_impacts(rows,audio['steps'],fps=FPS,sr=SR),
        reference='入力開始から1コマ後のカメラ変位に対する音のピークの先行時間。'))

if __name__=='__main__':
    if len(sys.argv)==1:scout()
    else:film_check(*sys.argv[1:])
