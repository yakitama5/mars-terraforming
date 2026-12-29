"""静止06の原画とログの来歴、独立起動9時刻との照合。"""
from replay import *
from score import capture
from illumination import masks

SPOTS=[1,214,341,421,541,554,694,720,756]


def check(take):
    final=OUT/take
    proof=final/'spot'
    approved=OUT/'still06'
    review=read(HERE/'review.json')
    still=review['stills'][-1]
    preview=review['previews'][-1]
    assert all(row['verdict']=='PASS' and row['cuts']==['PASS']*6 for row in [still,preview])
    assert still['take']==approved.name and preview['take']=='preview02'
    assert digest(approved/'qa/capture.json')==still['capture_sha256']
    assert digest(approved/'qa/validation.json')==still['validation_sha256']
    before=OUT/preview['take']
    assert digest(before/'qa/validation.json')==preview['validation_sha256']
    assert digest(before/read(before/'movie.json')['mp4'])==preview['mp4_sha256']
    assert digest(approved/'settings.json')==digest(proof/'settings.json')
    config=read(proof/'settings.json')
    for script,h in config['scripts'].items():assert digest(HOME/script)==h
    for k,v in dict(size=[1280,720],fps=30,shutter=.5,position='CENTER',color='AgX',pixel_aspect=[1,1],
                    blender='5.3.1',device='Metal M5 Pro',denoiser='OPENIMAGEDENOISE',persistent=False,light_tree=False).items():
        assert config[k]==v
    archive=read(approved/'qa/validation.json')['files']
    previous=read(approved/'qa/capture.json')
    assert digest(approved/'cycles.log')==previous['cycles_sha256']
    checked=capture(approved)
    assert checked['frames']==previous['frames']
    spots=capture(proof)
    assert [r['frame'] for r in spots['frames']]==SPOTS
    candidates={}
    comparisons={}
    for r in checked['frames']:
        f=r['frame']
        marker=approved/f'keys/{f:04}.json'
        assert digest(marker)==archive[str(marker.relative_to(HOME))]
        metadata=read(marker)
        assert metadata['samples']==32 and metadata['min_samples']==8 and metadata['threshold']==float(np.float32(.031))
        assert metadata['motion_blur'] and metadata['camera']['shutter_position']=='CENTER'
        assert metadata['sha256']==r['sha256'] and metadata['seconds']==r['seconds']
        assert Image.open(marker.with_suffix('.png')).size==(1280,720)
        candidates[f]=dict(**r,record_sha256=digest(marker))
        if f in SPOTS:
            new=read(proof/f'keys/{f:04}.json')
            for k in metadata:
                if k not in ('sha256','seconds'):assert metadata[k]==new[k],(f,k)
            a,b=[image(path/'keys',f)for path in (approved,proof)]
            err=abs(luma(a)-luma(b))
            values={name:dict(y_mae=float(err[mask].mean()),p95=float(np.quantile(err[mask],.95))) for name,mask in masks(f).items()}
            comparisons[f]=dict(first_s=metadata['seconds'],repeat_s=new['seconds'],original=metadata['sha256'],repeat=new['sha256'],regions=values)
            print('REPEAT',f,values['full'],max(v['y_mae']for v in values.values()),flush=True)
            assert max(v['y_mae']for v in values.values())<.25
    assert len(candidates)==188 and len(comparisons)==9
    results=dict(approved=approved.name,static=still['validation_sha256'],source_log=previous['cycles_sha256'],
       approved_settings=digest(approved/'settings.json'),preflight=preview['validation_sha256'],preview=preview['mp4_sha256'],
       guard_sha=digest(Path(__file__)),candidates=candidates,comparisons=comparisons,repeat_log=spots)
    path=final/'cache.json'
    if path.exists():assert read(path)==json.loads(json.dumps(results))
    else:save(path,results)
    print('CANDIDATES',len(candidates),'spot seconds',sum(r['seconds'] for r in spots['frames']))


if __name__=='__main__':check('final01')
