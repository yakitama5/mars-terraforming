"""静止審査の再利用条件。動画に合流できるのは時刻1以上のmainのみ。"""
from proof06 import *
from shots06 import PRIMARY,DECK
from prepare06 import inputs
def verify(folder):
    inputs()
    qa=folder/'qa'
    rec=read(qa/'capture.json')
    cfg=read(folder/'camera.json')
    assert cfg['resolution']==[1280,720,100]and cfg['shutter']==[True,.5,'CENTER']and cfg['pixel']==[1.,1.]and cfg['fps']==30
    assert cfg['blender']=='5.3.1'and cfg['device']=='GPU'and cfg['oidn_gpu']and cfg['denoiser']=='OPENIMAGEDENOISE'
    assert cfg['lights']==['Lunar noon']and cfg['smoke']=='atmosphere01'and cfg['samples']==36 and cfg['tree']and not cfg['persistent']
    assert cfg['clamp']==[13.,6.]and cfg['look']=='AgX - Medium High Contrast'and cfg['view']=='AgX'and cfg['seed']==0
    assert {f'{k}/{t:04}.png'for task in DECK.values()for k,frames in task.items()for t in frames}==set(rec['frames'])
    assert len(set(sha(folder/f'main/{t:04}.png')for t in PRIMARY))==len(PRIMARY)
    def rgba(a,shape):
        target=np.ones(shape,'f')
        target[:,:,:3]=a
        return hashlib.sha256(target.tobytes()).hexdigest()
    checks=[]
    for t in PRIMARY:
        path=folder/f'main/{t:04}.json'
        meta=read(path)
        assert meta['variant']=='main' and meta['identity']==sha(folder/'camera.json')
        assert meta['body']['lights']==cfg['lights']and meta['body']['sun']==float(np.float32(7.247))
        field,detail=film(t,1280,720)
        m=meta['optics']
        assert m['film']['hash']==rgba(field[:,:,None],(720,1280,4))
        if t<=29:
            F,T,ghost,ids=source(HOME/'atmosphere01',t)
            assert ids==m['identity']
            a,b=(F+ghost)[::-1],T[::-1]
        else:a,b=0.,1.
        assert m['F']==rgba(a,(720,1280,4))and m['T']==rgba(b,(720,1280,4))
        checks.append(dict(t=t,G=G0+t,maps=[m['F'],m['T'],m['film']['hash']],input=sha(path)))
    for g in ['reverse','repeat']:
        for t in DECK['repeat'][g]:
            a,b=[read(folder/f'{k}/{t:04}.json')for k in ('main',g)]
            assert a['camera']==b['camera']and a['body']==b['body']and a['optics']==b['optics']
    assert all(r['same']and not r['different_fields']for r in read(qa/'correspondence.json'))
    dump(qa/'fields.json',checks)
    sources=signature(*SRC6.glob('*.py'))
    for k,v in cfg['sources'].items():assert sha(BASE/k)==v;sources[k]=v
    dest=qa/'validation.json'
    proofs=['measure06','mirrors01','sky05','folds10','woven05','atmosphere01','beam128','replay32','replay128','survey01','fit06','grains03','terrain02']
    files={str(p.relative_to(HOME)):sha(p)for base in [folder,*[HOME/k for k in proofs]]for p in sorted(base.rglob('*'))if p.is_file()and p!=dest and p.name!='.DS_Store'}
    dump(dest,dict(quality=cfg,inputs=cfg['inputs'],sources=sources,files=files,frames=[t for t in PRIMARY if t],reference_only=0,groups=rec['groups']))
    print('VERIFIED',len(files),len(sources),len(PRIMARY)-1,sha(dest))
if __name__=='__main__':verify(HOME/sys.argv[1])
