"""第5章。旧画角の比較と、新しい旋回と放射輸送を別々に現像する。"""
from capture import *
import cut, time
from plume27 import volume,shutter
from plume27 import mantle
from director.capture_order import capture_order
from veiled47 import arc
from plume27.screen_radiance import screen_radiance
from concurrent.futures import ThreadPoolExecutor

ANCHOR=OUT/'scene05/masterV6_01'
# 全区間で同一時刻の露光を使用。切替えは軌道が同じ箇所に限る。
FIRST_NEW=51
LAST_NEW=482
LIMIT=596
BANK=OUT/'opacity36/fog36A'
EXTEND=OUT/'opacity36/fog36B'
def bank(f):
    return BANK if f<=730 else EXTEND
CURTAIN=698
PICKS={51,54,62,68,72,75,77,79,81,85,88,94,102,108,111,121,132,144,153,165,181,
       192,198,201,203,210,216,220,225,237,245,256,265,275,288,298,306,316,328,337,
       347,359,371,383,399,421,435,451,463,468,476,482,487,495,512,525,535,543,551,554,559,564,570,574,578,582,586,588,590,592,594,596}

def source(p):
    return {str(k.relative_to(BASE)):sha(k) for k in p}

def save_recipe(take,vol,full):
    files=[Path(__file__),SRC/'director/cut.py',SRC/'director/capture_order.py',SRC/'ignition26/countdown.py',SRC/'ignition26/trackclock.py',
           SRC/'director/capture.py',SRC/'director/prepare.py',HERE/'negative.py',HERE/'stock.py',
           take/'negative.json',take/'settings.json',take/'dolly.json',take/'manifolds.npy']
    if vol:files+=[SRC/'plume27'/f for f in ['volume.py','ember.py','spark_psf.py','transport.cpp','shutter.py','shutter_pose.py','screen_radiance.py']]+[
        SRC/'depth26/solids.py',SRC/'ignition26/raster.cpp',SRC/'plume27/mantle.py']
    if vol:files+=[*sorted((SRC/'waterline49').glob('*.py')),SRC/'waterline49/water.cpp',
          SRC/'steam50/grid.py',SRC/'steam50/column.py',SRC/'depth26/hardware.py',
        SRC/'spindrift52/jet.py',SRC/'torrent39/jet.py',SRC/'depth63/contact.hpp',SRC/'depth63/lens.py',
        SRC/'plume27/cinders.py']
    if vol:
        for name in ('radiometry70','streak71'):
            for ext in ('*.py','*.hpp','*.cpp'):
                files+=sorted((SRC/name).glob(ext))
        for ext in ('*.py','*.hpp','*.cpp'):
            files+=sorted((SRC/'fog74').glob(ext))
    if take.name.startswith('launch26WY'):
        files+=sorted((SRC/'surf59').glob('*.py'))
        files+=sorted((SRC/'glare59').glob('*.py'))
        files+=[SRC/'bolts62/seats.py']
    if take.name.startswith('launch26WYZ'):
        files+=sorted((SRC/'aerosol68').glob('*.py'))
        files+=sorted((SRC/'flight68').glob('*.py'))
        files+=[OUT/'aerosol68/mask.npz']
    if vol and full:
        files+=[bank(f)/f'{f:04}.{ext}'for f in range(CURTAIN,LIMIT+cut.SHIFT+1)for ext in ('npy','json')]
        files+=[BANK/'final.log',SRC/'opacity36/run.py',SRC/'opacity36/extract.py']
        files+=optical_files()
    return source(files)

def optical_files():
    return [EXTEND/'final.log',EXTEND/'0730.npy',EXTEND/'0730.json',SRC/'mist47/extract.py',SRC/'mist47/run.py',
        *sorted((SRC/'veiled47').glob('*.py')),
        *(arc.OUT/f'{f:04}.{ext}'for f in range(724,740)for ext in ('png','json'))]

def join(x,y,b):
    if b<=0:return x
    if b>=1:return y
    linear=stock.LIGHT[x]*(1.-b)+stock.LIGHT[y]*b
    return np.rint(255*stock.kit.display(linear,stock.kit.VIEW)).clip(0,255).astype('u1')

def reference(t):
    g=number(5,t)
    record=read(FIRST/f'log/{g:04}.json')
    path=FIRST/f'plates/{g:04}.png'
    assert record['source']==sha(path)and record['frame']==t
    return path,record

def warm(take,full=False):
    f=take/'frames'
    frames=sorted(int(p.stem)for p in f.glob('*.json'))
    assert frames and all((f/f'{i:04}.png').is_file()for i in frames)
    if full:assert frames==list(range(FIRST_NEW+cut.SHIFT,LAST_NEW+cut.SHIFT+1))
    return frames

def process(take,frames,a,vol,full,more):
    f=int(cut.physical(a))
    sampled=(a<=LAST_NEW or not full)
    k=int(round(cut.camera(a)))
    prior,p=reference(k)
    before=get(prior)
    base=take if sampled else ANCHOR
    row=read(base/f'frames/{f:04}.json')
    pos=cut.frame(5,a)
    assert abs(row['sim'][0]-cut.state(f)[0])<.0001
    w=1.
    if sampled:
        r=row['screening']
        assert r['frame']==a and r['G']==pos
        assert abs(r['pressure']['pressure']-cut.thrust(a))<1.e-6
        assert r['construction']['embedded']==[8192,8192]
        # 後半の塔頂灯は高精度の再露光を含む。照明をつなぐ区間でもフレームは間引かない。
        if a<75:w=ascent.smooth(a,51.,72.)
        if full and a>458:w=1.-ascent.smooth(a,458.,482.)
        if a<=120 or a>=221:
            other=read(ANCHOR/f'frames/{k:04}.json')['camera']
            deviation=max(float(np.max(np.abs(np.subtract(row['camera'][key],other[key]))))
              for key in ('camera_world','lens_mm','fstop','exposure_ev','focus_m'))
            assert deviation<.00018,(a,deviation)
        else:
            deviation=None
            assert w==1.
        raw,meta=negative.select_plate(5,f,{5:(take,frames[0],frames[-1])},False)
        assert meta['input_hash']==row['sha256']
        developed=stock.finish(raw,5,f)
        b=join(before,developed,w)
    else:
        assert k==f and p['receipt']==sha(ANCHOR/f'frames/{f:04}.json')
        b=before
        w,deviation=0.,0.
        meta=dict(input=BASE/p['input'],input_hash=p['input_hash'],receipt=p['receipt'],settings=p['settings'],
                     recipe=p['recipe'],samples=p['samples'],seconds=p['seconds'],rendered=True)
    stamp=dict(frame=f,scene=5,G=number(5,f),screen_G=pos,screen_frame=a,seconds=(pos-1)/30,
         prior_G=number(5,k),clock=cut.camera(a),physical_time=(a-cut.LAUNCH)/30,flight=row['sim'],
         weight=w,camera_error=deviation,negative=meta['input'],exposure=meta,first=sha(FIRST/f'log/{number(5,k):04}.json'))
    if not vol or a<=cut.IGNITION or a>=LIMIT:
        return prior,b,b,stamp,None
    exposure,front=arc.apply(b,f,row)
    (rays,c,z),travel,count=shutter.shoot(row,1280,720,a,more,threads=5)
    rays=mantle.combine(exposure,rays,ascent.height(f))
    mask=None
    if f>=CURTAIN:
        field=bank(f)/f'{f:04}.npy'
        visible=np.load(field,allow_pickle=False)
        ticket=read(field.with_suffix('.json'))
        assert ticket['sha256']==sha(field) and ticket['input']['frame']==f
        assert ticket['input']['record']==sha(ANCHOR/f'frames/{f:04}.json')
        assert abs(ticket['stats']['mean']-visible.mean())<1.e-6
        # 煙の透過率を、フレアを発生させる前の光路に適用。
        # 終端は実際の燃焼層の消失と一致。濃い煙は前景の透過率で遮蔽する。
        aperture=np.sqrt(max(0.,float(row['vfx']['radiance'])))
        weight=ascent.smooth(aperture,0.,.455)
        bright=rays[:,:,6]>.15
        mask=dict(sha=sha(field),gain=weight,mean=float(visible.mean()),
                  beam=float(visible[bright].mean()) if bright.any()else None,
                  scattered=float((visible*rays[:,:,6]).sum()/max(1.e-10,rays[:,:,6].sum())))
        rays=screen_radiance(rays,visible,weight)
    developed,stats=volume.expose(exposure,rays,z,c,a,travel=travel)
    stats['backlight']=front
    stats['foreground']=mask
    stats['samples']=count
    return prior,b,developed,stamp,stats

def process_one(a,take,frames,target,second,full,more):
    f=int(cut.physical(a))
    g=number(5,f)
    stem=f'{g:04}.png'
    t=time.monotonic()
    state=second/f'exposures/{f:04}.json'
    if state.exists():
        previous=read(state)
        for (row,obs),out in zip(previous,(target,second)):
            assert row['G']==g and row['source']==sha(out/'after'/stem) and row['original']==sha(out/'before'/stem)
            if obs:assert obs['sha']==sha(BASE/obs['pair'])
        return previous
    prior,intermediate,final,stamp,water=process(take,frames,a,True,full,more)
    assert intermediate.shape==final.shape==(720,1280,3)
    items=[]
    for out,prev,after,detail in ((target,prior,intermediate,{}),(second,target/'after'/stem,final,dict(transport=water))):
        link(prev,out/'before'/stem)
        dest=out/'after'/stem
        if dest.exists():assert np.array_equal(get(dest),after)
        elif np.array_equal(get(prev),after):link(prev,dest)
        else:write(dest,after)
        before=get(prev)
        diff=cv2.absdiff(after,before)
        row=dict(**stamp,**detail,original=sha(prev),source=sha(dest),mean_change=float(diff.mean()),
                 max_change=int(diff.max()))
        need=(not full or a in PICKS) and (out==target and a<=LAST_NEW or out==second and water is not None)
        obs=pair(out,before,after,row,f) if need else None
        if obs:obs.update(screen_frame=a,screen_G=row['screen_G'],prior_G=row['prior_G'])
        items.append((row,obs))
    dump(state,items)
    print(f'F{a} raw {f} {(time.monotonic()-t):.2f}s',flush=True)
    return items

def proof_of_exposures(src,frames):
    events=[]
    for line in (src/'measured.log').read_text(errors='replace').splitlines():
        if line.startswith('SHOT '):
            _,group,frame,seconds=line.split()
            assert group=='frames'
            events.append(('saved',int(frame)))
        elif line.startswith('VERIFIED RESUME '):
            _,_,group,frame=line.split()
            assert group=='frames'
            events.append(('verified',int(frame)))
    sequence=capture_order(events,frames)
    data=equipment(src,5,sequence)
    data['resumed']=[frame for op,frame in events if op=='verified']
    assert [q['frame']for q in data['measured']]==sequence
    return data

def run(take,base,vol,mode='pilot'):
    assert all(p.isidentifier()for p in (take,base,vol)) and mode in ('pilot','full','develop')
    src=OUT/'scene05'/take
    full=mode!='pilot'
    frames=warm(src,mode=='full')
    out,second=HOME/base,HOME/vol
    more=np.load(src/'manifolds.npy',mmap_mode='r')
    assert more.shape==(971112,3,3) and more.dtype==np.float32
    for folder,sim in ((out,False),(second,True)):
        make(folder)
        recipe=save_recipe(src,sim,full)
        if (folder/'recipe.json').exists():assert read(folder/'recipe.json')==recipe
        else:dump(folder/'recipe.json',recipe)
    if full:
        samples=[f-cut.SHIFT for f in frames]
        if mode=='full':samples+=list(range(LAST_NEW+1,LIMIT+1))
    else:samples=[f-cut.SHIFT for f in frames]
    (second/'exposures').mkdir(exist_ok=True)
    pairs=[]
    for a in samples:
        pairs.append(process_one(a,src,frames,out,second,full,more))
    if mode=='develop':return
    hardware=proof_of_exposures(src,frames)
    for idx,folder in enumerate((out,second)):
        r=[j[idx][0]for j in pairs]
        obs=[j[idx][1]for j in pairs if j[idx][1]is not None]
        record(folder,r,obs,scene=5,take=take,mode=mode,hardware=hardware,clock=sha(HOME/'times.json'),
               code=sha(folder/'recipe.json'),base='C'if idx==0 else base)

if __name__=='__main__':run(*sys.argv[1:])
