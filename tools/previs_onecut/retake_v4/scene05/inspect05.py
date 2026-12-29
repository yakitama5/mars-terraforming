"""承認済み最終原画と全VDBのメタデータを原本への書き出しなしで確認。"""
from base05 import *
import openvdb,boil_grid
HERE.mkdir(parents=True,exist_ok=True)
review=read(LOCAL/'review.json')['finals'][-1]
assert review['state']=='COMPLETE' and review['take']=='final01' and review['verdict']=='PASS' and review['count']==636
assert sha(LAST/'handoff.json')==review['handoff_sha256']=='e404e2c7fc6e120dc8f187aac359952e1c8d706929a0274dadcf05a6d7cf8e9e'
h=read(LAST/'handoff.json')
assert sha(LAST/h['mp4'])==review['mp4_sha256']=='034f59398c819d3b8babf16dd331b95795685ca4d718644729c44bcd6f523eed'
assert sha(LAST/'qa/validation.json')==review['validation_sha256']
v=read(LAST/'qa/validation.json')
files={}
for root,values in [(LAST,v['files']),(BASE,v['sources']),(BASE,h['inputs']),(BASE,h['trajectory']),(LAST,read(LAST/'qa/checksums.json'))]:
    for p,digest in values.items():
        file=root/p
        k=str(file.relative_to(BASE))
        if k not in files:files[k]=sha(file)
        assert files[k]==digest,k
print('VERIFIED previous',len(files),flush=True)
tag=hashlib.sha256((V3/'pyro.swift').read_bytes()+(V3/'pressure.py').read_bytes()).hexdigest()[:16]
assert tag=='b6bc3556ac1f1b9e'
rows=[]
for kind,start,end in [('runoff',163,344),('vorticity',323,391),('plume',0,5)]:
    for n in range(start,end+1):
        tile=kind=='plume'
        path=(boil_grid.directory()/(boil_grid.TILES[n]+'.vdb') if tile else BASE/'assets/motion_cache_v3'/f'{kind}_{tag}/trace{n:04}.vdb')
        mark=path.with_suffix('.json')
        info=read(mark)
        assert sha(path)==info['sha256']
        grids={g.name:g.valueTypeName for g in openvdb.readAllGridMetadata(str(path))}
        if tile:
            assert info['name']==path.name and set(grids)=={'density','mixing'}
        else:
            assert info['metal'] and info['device']=='Apple M5 Pro' and info['shape']==[320,216,144]
            assert info['frame']==n and info['dt']==1/60 and info['jacobi']==12
            assert info['voxel_m']==(.224 if kind=='runoff' else .04)
            assert set(grids)=={'density','velocity','mist','fire'}
        rows.append(dict(kind=kind,key=n,path=str(path.relative_to(BASE)),meta_sha=sha(mark),record=info,grids=grids))
    print('VERIFIED',kind,end-start+1,flush=True)
seal(HERE/'input.json',dict(files=files,volumes=rows,tag=tag,review=review,land=sha(LAND),
          sources={str(p.relative_to(BASE)):sha(p) for p in [V3/'pyro.swift',V3/'pressure.py',V3/'boil_grid.py',V3/'weather_grid.py']}))
