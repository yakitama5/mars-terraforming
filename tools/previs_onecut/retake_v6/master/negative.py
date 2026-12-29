"""出所と撮影設定を露光ごとに点検し、章をまたいで同じ光学処理を施す。"""
import sys
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import cv2
from timeline import *
import stock
import grass_exit
import clouds
import blocker
import time
from gates import book,approvals
from roll import class_name,select,TOOLS

cv2.setNumThreads(1)

@lru_cache(None)
def setup(folder,s,proxy):
    source={2:'settings',4:'settings',5:'settings',6:'camera',7:'source'}[s]
    cfg=folder/(source+'.json')
    a=read(cfg)
    assert a['blender']=='5.3.1'
    if s==7:
        assert a['profile']==('proxy'if proxy else 'native')and not a['standalone']
    else:
        assert a['device']=='GPU'and a['oidn_gpu']
        assert a.get('denoiser',a.get('denoise'))=='OPENIMAGEDENOISE'
        assert a['shutter']==([True,.5,'CENTER']if s==6 else .5)and a['fps']==30
        if s!=6:assert a['preview']==proxy
        if s!=2:assert a['resolution'][:2]==([854,480]if proxy else [1280,720])
    if s in (6,7):assert len(a['hardware'])==1 and 'Apple M5 Pro'in a['hardware'][0]
    term={2:'take',4:'recipe',5:'negative',6:'camera',7:'source'}[s]
    stamp=folder/(term+'.json')
    if s==2:assert read(stamp)['stages']=='1234'
    return dict(config=sha(cfg),recipe=sha(stamp),samples=a.get('samples'))

def fresh(folder,s,f,proxy):
    p=folder/f'frames/{f:04}.png'
    t=read(p.with_suffix('.json'))
    a=setup(folder,s,proxy)
    assert t.get('output_frame',t['frame'])==f and sha(p)==t['sha256'],p
    if s in (2,4,5):assert t['settings']==a['config']
    if s in (5,6,7):assert t['G']==number(s,f)
    if s==2:
        assert t['origin']=='scene02'and abs(t['actual_frame']-t['source'])<.0001
        assert a['samples']==(12 if proxy else 32)
    if s==4:
        assert t['level']==7 and t['recipe']==a['recipe'] and t['variant']=='frames'
        assert t['frame']==(f if f<=423 else f+87)
        # 旧室内原板の雲と粒子の時計。納品のPTSは出力コマに対し別に決める。
        assert t['global_frame']==1416+t['frame']
        u=min(1.,max(0.,(f-395)/28))
        assert abs(t['assembly_clock']-f-87*u**3*(10+u*(-15+6*u)))<1e-7
    if s==5:
        assert t['source']==a['recipe'] and t['mode']=='launch'and t['group']=='frames'
        assert t['shutter']==.5 and not t['animated']and t['denoise']=='OPENIMAGEDENOISE'and t['gpu_oidn']
        assert max(abs(i-j)for i,j in zip(t['vfx']['evaluated'],[0.,0.,ascent.height(f)]))<.0001
    if s==6:
        assert t['identity']==a['config']and t['variant']=='main'and t['samples']==a['samples']
    if s==7:
        assert t['source']==a['recipe']and t['mode']=='main'and t['group']=='frames'
        setup7=t['state']['setting']
        assert setup7['device']=='GPU'and setup7['oidn_gpu']and setup7['denoiser']=='OPENIMAGEDENOISE'
        assert setup7['shutter']==[True,'CENTER',.5]and setup7['fps']==[30,1.]
        assert t['exposure']==[f-.25,f+.25]
        if 313<f<560:stock.skyplate.match_mars(f,t['state']['view'])
    return p,dict(input_hash=t['sha256'],receipt=sha(p.with_suffix('.json')),settings=a['config'],recipe=a['recipe'],
        samples=t.get('samples',a['samples']),seconds=t['seconds'])

def select_plate(s,f,ranges,proxy):
    folder,first,last=ranges.get(s,(None,0,0))
    changed=first<=f<=last
    if changed:
        path,metadata=fresh(folder,s,f,proxy)
        bgr=get(path)
        assert bgr.shape[:2]==((480,854)if proxy else (720,1280))
        if s==2 and grass_exit.START<=f<grass_exit.STOP:
            bgr,metadata['lighting_overlap']=grass_exit.take(f,path,bgr)
        tick=emulsion(s,f)
        if film.opacity(tick)>0:
            assert s in (5,6,7)
            bgr=film.develop(bgr,tick)
    else:
        path=old(s,f)
        source=prior()[OLD[s-1]+f-1]
        bgr=get(path)
        if proxy:bgr=cv2.resize(bgr,(854,480),interpolation=cv2.INTER_AREA)
        metadata=dict(input_hash=source['source'],receipt=source['input_hash'],original=source['input'],samples=None,seconds=0)
    return bgr,dict(input=path,rendered=changed,emulsion=emulsion(s,f),**metadata)

def foreground(path,f):
    t=read(path.with_suffix('.json'))
    meta=t['foreground']
    mask=path.parent.parent/'mattes'/f'{f:04}.npz'
    assert sha(mask)==meta['sha256'] and meta['program']==sha(Path(blocker.__file__))
    assert meta['engine']==sha(clouds.GRID/'room.dylib') and meta['subpixels']==16
    with np.load(mask) as a:actor=a['coverage']
    assert actor.shape==(720,1280) and int((actor>0).sum())==meta['pixels']
    if 'union' in meta:
        assert meta['union']==sha(HERE/'occupied.py') and meta['inventory']==sha(clouds.GRID/'room.json')
        assert len(meta['mesh'])==64 and sum(meta['parts'].values())==meta['triangles']
        return {'evaluated':actor}
    return actor

def print_frame(row,root,ranges,proxy,recipe):
    s,f,g=row['scene'],row['frame'],row['G']
    path=root/f'plates/{g:04}.png'
    log=root/f'log/{g:04}.json'
    if log.is_file():
        r=read(log)
        assert r['processing']==recipe and row.items()<=r.items()
        assert sha(BASE/r['input'])==r['input_hash']and sha(path)==r['source']
        if r['rendered']:
            assert sha((BASE/r['input']).with_suffix('.json'))==r['receipt']
            if s==4 and f<=248:foreground(BASE/r['input'],f)
            if s==2 and grass_exit.START<=f<grass_exit.STOP:
                assert r['lighting_overlap']==grass_exit.comply(f,BASE/r['input'])
                old(2,f)
        return r
    negative,info=select_plate(s,f,ranges,proxy)
    actor=foreground(info['input'],f) if s==4 and f<=248 and info['rendered'] else None
    lines=[]
    developed=stock.finish(negative,s,f,actor=actor,lines=lines)
    if lines:info['sky_marks']=lines
    assert cv2.imwrite(str(path),developed,[cv2.IMWRITE_PNG_COMPRESSION,2])
    diff=cv2.absdiff(developed,negative)
    r=dict(**row,**info,source=sha(path),processing=recipe,grade_mae=float(np.mean(diff)),
           grade_max=int(diff.max()),grade_clipping=int(np.sum((developed==255)&(negative!=255))),
           mean_rgb=list(cv2.mean(developed)[:3][::-1]))
    dump(log,r)
    return read(log)

def sources(root):
    paths=[Path(__file__),HERE/'clear_sky.py',root/'shoot.json',Path(film.__file__),Path(stock.kit.__file__),
           BASE/'assets/v4_retake_assets/scene04/still01c/window.json',
           BASE/'assets/v4_retake_assets/scene01/final01/end_state.json',
           BASE/'assets/v4_retake_assets/scene01/final01/camera.json',
           OUT/'baseline/v5_plates.json',SRC/'nanokit.py',SRC/'design/kit-index.json']
    paths.extend(HERE/k for k in ['timeline.py','stock.py','grass_exit.py','skyplate.py','skylight.py','clouds.py',
        'scatter.cpp','detach.py','vapour.py','sight_mars.py','roll.py','shots.json'])
    paths.extend(HERE/k for k in ['blocker.py','occupied.py','sight_room.py','aperture.cpp'])
    paths.extend(clouds.GRID/k for k in ['layers.json','mars.json','clouds.dylib','room.dylib',
                 'room.npz','room.json','aperture/room.json'])
    geometry=read(clouds.GRID/'aperture/room.json')
    assert geometry['program']==sha(HERE/'blocker.py') and geometry['cpp']==sha(HERE/'aperture.cpp')
    assert geometry['source']==sha(clouds.GRID/'room.json') and geometry['engine']==sha(clouds.GRID/'room.dylib')
    assert all(sha(clouds.GRID/f'aperture/{o["f"]:04}.png')==o['sha']for o in geometry['frames'])
    paths.extend(clouds.GRID/(k+'.npy') for k in clouds.NAMES)
    paths.extend(clouds.GRID/(k+clouds.REVISION+ext) for k in clouds.NAMES[1:]for ext in ('.json','.npy'))
    assert stock.skyplate.MOTION['source']==sha(BASE/'assets/v4_retake_assets/scene02/motion01/stage.blend')
    return {str(p.relative_to(BASE)):sha(p)for p in paths}

def available(row,ranges):
    s,f=row['scene'],row['frame']
    folder,first,last=ranges.get(s,(None,0,0))
    if f<first or f>last:return True
    receipt=folder/f'frames/{f:04}.json'
    return receipt.is_file()and receipt.stat().st_mtime<time.time()-3.

def finish(stage,index,workers=3,mode='all'):
    assert stage in ('B','C')
    assert mode in ('all','available')
    proxy=stage=='B'
    root=book(stage,index)
    plan=read(root/'shoot.json')
    assert plan['approvals']==approvals(stage)
    ranges={s:(OUT/f'scene{s:02}'/class_name(s,stage,r),a,b)for s,r,a,b in select(stage,index)}
    assert plan['table']==read(HERE/'shots.json')
    src=sources(root)
    master=root/'recipe.json'
    if master.is_file():assert read(master)==src
    else:dump(master,src)
    processing=sha(master)
    (root/'plates').mkdir(exist_ok=True)
    (root/'log').mkdir(exist_ok=True)
    prior()
    result=[]
    todo=[r for r in sequence() if mode=='all'or available(r,ranges)]
    # 初期化中のキャッシュ作成が同時に走らないよう、先に密度場を検算して開く。
    for i in range(3):
        clouds.grid(i)
        if i:clouds.grid(i,True)
    with ThreadPoolExecutor(int(workers))as pool:
        for r in pool.map(lambda rec:print_frame(rec,root,ranges,proxy,processing),todo):
            result.append(r)
            if r['G']%60==0:print('DEVELOPED',stage,r['G'],r['scene'],r['frame'],flush=True)
    if mode=='available':
        print('PROGRESS',stage,len(result),'/',N,flush=True)
        return
    assert len(result)==N and [r['G']for r in result]==list(range(1,N+1))
    assert sum(r['rendered']for r in result)==sum(b-a+1 for _,a,b in ranges.values())
    repeats=[r['G']for l,r in zip(result,result[1:])if l['source']==r['source']]
    assert not repeats,repeats
    dump(root/'order.json',result)
    dump(root/'print.json',dict(approvals=plan['approvals'],recipe=processing,order=sha(root/'order.json'),
        repeated=repeats,frames=N,counts={str(s):sum(r['scene']==s and r['rendered']for r in result)for s in range(1,8)}))

if __name__=='__main__':finish(*sys.argv[1:])
