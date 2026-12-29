"""散水と飛沫の再撮影。全画面を現像して初回のカメラ、支持腕、機体の位置と照合する。"""
from pathlib import Path
import os
import sys
import subprocess
import numpy as np
TEMP=Path(__file__).resolve().parent
sys.path.insert(0,str(TEMP.parent/'master'))
from timeline import *
from gates import book
from changed_leaves import changed_leaves
from negative import fresh
from rounds import lensfilm,nanokit
from metal import inspect
from splice import splice
import stock
import flow
import clearance
import facet
import ribbon

PILOT=(89,108,120,133,136,138,141,143,145,151,155,156,157,161,163,165,170,184,207,235,258,294,343,360,375,398,409)
SPAN=list(range(flow.START+1,flow.END))
SAMPLE=sorted(set((*PILOT,*range(122,174),*range(90,410,15))))
R=book('C',1)
V=OUT/'scene05'
BASELINE=V/'masterV6_01'

def key(f):
    return f'{number(5,f):04}'

def where(version):
    assert version.startswith('spray') and version.isidentifier()
    return R/version

def plate(folder,f):
    return folder/(key(f)+'.png')

def same(a,b):
    assert a['frame']==b['frame']
    a,b=[{k:v for k,v in r.items() if k not in (
        'source','seconds','sha256','additional_water')}for r in (a,b)]
    # シャッター位置、焦点距離、シード、スモーク、散水時計、露光は同じ。
    # 座標変換をし直した剛体の丸めだけはメートル単位で実測し記録する。
    assert a['camera']==b['camera'] and a['settings']==b['settings']
    for k in ('sim','assembly','sea','lights','samples','seed','group','mode','shutter'):
        assert a[k]==b[k],k
    for k in a:
        if k!='vfx':assert a[k]==b[k],k
    changes=[]
    for path,left,right,delta in changed_leaves(a['vfx'],b['vfx']):
        assert path[0] in ('placement_check','evaluated','passage'),(path,left,right)
        assert delta is not None and delta<1.e-5,(path,delta)
        changes.append([list(path),delta])
    return changes

def measure(src,f,out,fan):
    before=plate(out/'before',f)
    after=plate(out/'after',f)
    picture=plate(R/'plates',f)
    log=R/f'log/{key(f)}.json'
    first=out/f'log/{key(f)}.json'
    assert not(R/'order.json').exists()
    r=read(log)
    assert r['frame']==f and r['scene']==5 and sha(picture)==r['source']
    assert film.opacity(r['emulsion'])==0. and r['rendered']
    if not before.exists():os.link(picture,before)
    if not first.exists():os.link(log,first)
    assert sha(first)==sha(log) and sha(before)==r['source']
    a,old=fresh(BASELINE,5,f,False)
    b,new=fresh(src,5,f,False)
    assert BASE/r['input']==a and old.items()<=r.items()
    prev,curr=map(lambda u:read(u.with_suffix('.json')),(a,b))
    deviation=same(prev,curr)
    extra=curr['additional_water']
    d=flow.drops(f)
    radius=clearance.radii(f,d)
    assert extra['mask']==clearance.signature(d)
    assert extra['weight']==flow.transition(f)
    assert extra['count']==int(np.count_nonzero(radius))
    assert extra['splash']==int(np.count_nonzero((radius>0)&d['hit']))
    assert sum(extra['channels'])==extra['count']
    assert extra['radii']==hashlib.sha256(radius.astype('f').tobytes()).hexdigest()
    for name,data in zip(('fluid','speed','coverage'),ribbon.expose(f,fan)):
        assert extra[name]==hashlib.sha256(data.astype('f').tobytes()).hexdigest(),(name,f)
    original=get(before)
    assert np.array_equal(stock.finish(get(a),5,f),original)
    raw=get(b)
    developed=stock.finish(raw,5,f)
    assert developed.shape==original.shape==(720,1280,3)
    if after.exists():assert np.array_equal(get(after),developed)
    else:assert cv2.imwrite(str(after),developed,[cv2.IMWRITE_PNG_COMPRESSION,2])
    diff=cv2.absdiff(raw,developed)
    delta=cv2.absdiff(original,developed)
    rec=dict(frame=f,negative=b,first=sha(first),original=r['source'],source=sha(after),receipt=new,
        extra=extra,rounding=deviation,mean_change=float(delta.mean()),max_change=int(delta.max()),
        metrics=dict(grade_mae=float(diff.mean()),grade_max=int(diff.max()),
            grade_clipping=int(np.sum((developed==255)&(raw!=255))),mean_rgb=list(cv2.mean(developed)[:3][::-1])))
    pair=out/f'pairs/{f:04}.png'
    row=None
    if f in SAMPLE:
        combined=cv2.hconcat((original,developed))
        if pair.exists():assert np.array_equal(get(pair),combined)
        else:assert cv2.imwrite(str(pair),combined,[cv2.IMWRITE_PNG_COMPRESSION,3])
        row=dict(frame=f,pair=pair,sha=sha(pair),original=rec['original'],source=rec['source'],
                 compare=lensfilm.compare(original[:,:,::-1],developed[:,:,::-1]))
    return rec,row

def join(out,f):
    window=range(f-3,f+4)
    a,b=[[get(plate(out/k if i in SPAN else R/'plates',i))for i in window]for k in ('before','after')]
    result=splice(a,b)
    result['first']=f-3
    result['center']=f
    return result

def screen(out,side):
    """両端に元の画を1秒ずつ含む。カメラの画角と上映速度を維持する。"""
    frames=range(SPAN[0]-30,SPAN[-1]+31)
    path=out/(side+'_480p30.mp4')
    temp=path.with_suffix('.part.mp4')
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pixel_format','bgr24','-framerate','30',
          '-video_size','1280x720','-i','-','-an','-vf','scale=854:480:flags=lanczos:out_color_matrix=bt709,setsar=ratio=1280/1281:max=10000',
          '-c:v','libx264','-threads','3','-crf','14','-pix_fmt','yuv420p','-colorspace','bt709',
          '-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(temp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in frames:
            frame=get(plate(out/side if i in SPAN else R/'plates',i))
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        assert proc.wait()==0
    props=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(temp)]))
    stream,=props['streams']
    assert stream['display_aspect_ratio']=='16:9' and stream['sample_aspect_ratio']=='1280:1281'
    assert stream['color_space']=='bt709' and stream['avg_frame_rate']=='30/1'
    capture=cv2.VideoCapture(str(temp))
    assert capture.get(cv2.CAP_PROP_FPS)==30
    count=0
    while True:
        ok,image=capture.read()
        if not ok:break
        assert image.shape==(480,854,3)
        if count:assert not np.array_equal(image,previous)
        previous=image
        count+=1
    capture.release()
    assert count==len(frames)
    temp.replace(path)
    return dict(file=path,sha=sha(path),fps=30,frames=count,first=frames.start,last=frames.stop-1)

def prepare(version,take,mode):
    out=where(version)
    assert mode in ('pilot','full')
    complete=mode=='full'
    shot=SPAN if complete else list(PILOT)
    assert take.isidentifier() and take.startswith('stockSpray')
    src=V/take
    assert sorted(int(x.stem)for x in (src/'frames').glob('*.json'))==shot
    assert not (out/'compare.json').exists()
    devices=inspect(src,5,shot)
    old=read(BASELINE/'negative.json')
    new=read(src/'negative.json')
    assert old.items()<=new.items()
    assert new['clearance']==sha(clearance.OUT/'mask.npz')
    assert new['supply']==sha(BASE/'v3/spray.py')
    assert all(sha(TEMP/k)==v for k,v in new['addition'].items())
    surfaces=clearance.OUT/'facet.json'
    geom=read(surfaces)
    assert geom['status']=='PASS' and geom['visible_conflicts']==geom['unresolved']==0
    for k in ('facet.py','facet.cpp','ribbon.py','flow.py','clearance.cpp','clearance_bake.py'):
        assert geom['hashes'][k]==sha(TEMP/k),k
    assert geom['hashes']['spray.py']==new['supply']
    assert geom['hashes']['release.npz']==sha(src/'release.npz')==sha(BASELINE/'release.npz')
    assert geom['hashes']['keys.json']==sha(src/'keys.json')==sha(BASELINE/'keys.json')
    assert sha(src/'settings.json')==sha(BASELINE/'settings.json')
    assert sha(src/'trajectory.json')==sha(BASELINE/'trajectory.json')
    for s in ('before','after','pairs','log'):(out/s).mkdir(parents=True,exist_ok=True)
    observations=[]
    captures=[]
    fan=facet.make_fan()
    for f in shot:
        rec,row=measure(src,f,out,fan)
        captures.append(rec)
        if row:observations.append(row)
        if f%25==0:print('WATER',f,rec['extra']['count'],round(rec['mean_change'],4),flush=True)
    films=[screen(out,k) for k in ('before','after')] if complete else []
    joins=[join(out,f)for f in (SPAN[0],SPAN[-1])] if complete else []
    proof=out/'light.json'
    dump(proof,dict(take=take,mode=mode,program=sha(Path(__file__)),splice=sha(TEMP/'splice.py'),
        negative=sha(src/'negative.json'),surface_check=sha(surfaces),devices=devices,
        captures=captures,joins=joins,screen=films))
    dump(out/'compare.json',dict(kit=nanokit.PIN,proof=sha(proof),observations=observations))
    print('CHECKED',version,len(observations),len(captures),[len(c['rounding']) for c in captures if c['rounding']][:6])

def use(version):
    out=where(version)
    report=read(out/'light.json')
    proof=sha(out/'light.json')
    assert report['mode']=='full' and report['program']==sha(Path(__file__))
    assert read(out/'compare.json')['proof']==proof and report['splice']==sha(TEMP/'splice.py')
    assert [r['frame'] for r in report['captures']]==SPAN
    assert len(report['screen'])==2 and all(sha(BASE/r['file'])==r['sha'] for r in report['screen'])
    review=SRC/'reviews'/f'{version}.md'
    assert f'CUT {version}: PASS |' in review.read_text()
    assert not(R/'order.json').exists() and not(R/'encoded.json').exists()
    for rec in report['captures']:
        f=rec['frame']
        first=out/f'log/{key(f)}.json'
        file=plate(R/'plates',f)
        log=R/f'log/{key(f)}.json'
        source=plate(out/'after',f)
        assert sha(first)==rec['first'] and sha(plate(out/'before',f))==rec['original']
        assert sha(file) in (rec['source'],rec['original'])
        assert sha(source)==rec['source']
        assert read(log)['source'] in (rec['source'],rec['original'])
        a=read(first)
        origin,record=fresh(V/report['take'],5,f,False)
        assert origin==BASE/rec['negative'] and rec['receipt']==record
        assert np.array_equal(stock.finish(get(origin),5,f),get(source))
        a['first_negative']={k:a[k] for k in ('input',*record)}
        a.update(rec['metrics'],input=origin,**record,source=rec['source'],first_exposure=rec['original'],
                 water_proof=proof,water_vote=sha(review))
        tmp=file.with_suffix('.water.png')
        if not tmp.exists():os.link(source,tmp)
        assert sha(tmp)==rec['source']
        tmp.replace(file)
        dump(log,a)
    print('ADOPTED',version,len(SPAN))

if __name__=='__main__':
    {'prepare':prepare,'use':use}[sys.argv[1]](*sys.argv[2:])
