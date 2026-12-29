"""審査ファイルを入力・コード・撮影機器・原画・復号と一緒に確定する。"""
from evaluated06 import *
def verify(take):
    qa=take/'qa';w,h=dims(take)
    if h==480:confirm(take)
    cfg=read(take/'camera.json')
    atm=HOME/cfg['smoke']
    high=beam(atm,14,False)
    layers=[take,atm,high]
    sources=set(SRC6.glob('*.py'))|{Path(movie.__file__),Path(movie.FF)}
    for module in list(sys.modules.values()):
        path=getattr(module,'__file__',None)
        if path and path.endswith('.py')and Path(path).resolve().is_relative_to(BASE):sources.add(Path(path).resolve())
    logs={}
    for root in layers:
        cap=read(root/'qa/capture.json')
        for k,s in cap['logs'].items():
            assert sha(root/k)==s
        for k,s in cap['identity'].items():
            assert sha(root/k)==s
            settings=read(root/k)
            assert settings['oidn_gpu']and settings['blender']=='5.3.1'and settings['tree']
            if root==take:assert settings['persistent']==False
            else:
                script=SRC6/('mist06.py'if root==atm else'mist128_06.py')
                assert settings['sources'][version(script)]==sha(script)
                assert 'assert cy.use_light_tree and not sc.render.use_persistent_data and sc.render.use_motion_blur'in script.read_text()
            for p,z in settings['sources'].items():assert sha(BASE/p)==z;sources.add(BASE/p)
        for k,r in cap['frames'].items():
            path=root/k
            assert sha(path)==r['sha256']and sha(path.with_suffix('.json'))==r['json']and sha(path.with_suffix('.npz'))==r['npz']
            assert r['oidn']and all('Metal'in d and 'Apple M5 Pro'in d for d in r['gpu'].values())
        logs[root.name]=dict(capture=sha(root/'qa/capture.json'),groups=cap['groups'],total=len(cap['frames']))
    prev=predecessor(take)
    for scene in [take,prev]:
        mov=read(scene/'movie.json')
        assert mov['sha256']==sha(scene/mov['mp4'])and mov['capture_sha256']==sha(scene/'qa/capture.json')
        assert mov['decode_sha256']==sha(scene/'qa/decoded.json')
    clip=read(qa/'edge.json')
    assert sha(qa/'boundary.mp4')==clip['sha256']and len(clip['rows'])==30
    info=read(qa/'decode_timed.json');decoded0=read(qa/'decoded.json')
    assert info['frames']==len(decoded0)==360
    assert read(qa/'edge_timed.json')['frames']==30
    for m in decoded0:assert m['source']==sha(take/f"frames/{m['frame']:04}.png")and m['png']==sha(take/f"decoded/{m['decoded']:04}.png")
    out=qa/'validation.json'
    roots=layers+[HOME/f'optics{h}',HOME/f'sky{h}']
    files={version(p):sha(p) for root in roots for p in sorted(root.rglob('*'))if p.is_file()and p!=out and p.name!='.DS_Store'}
    take_sources=signature(*[p for p in sources if p.is_relative_to(BASE)])
    record=dict(size=[w,h],frames=list(range(1,361)),reference_only=0,files=files,sources=take_sources,logs=logs,
       previous=filehash(prev/read(prev/'movie.json')['mp4']),still=filehash(STILL/'qa/validation.json'),configuration=cfg,
       ffmpeg=dict(path=movie.FF,sha256=sha(Path(movie.FF))),motion=filehash(MOTION/'data.json'),edge=sha(qa/'boundary.mp4'),
       movie=read(take/'movie.json'),timed=info)
    dump(out,record)
    print('VERIFIED ledger',len(files),len(take_sources),sha(out))
if __name__=='__main__':verify(HOME/sys.argv[1])
