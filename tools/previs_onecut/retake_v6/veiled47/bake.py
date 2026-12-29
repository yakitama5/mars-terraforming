"""原板のAgX応答を差し替え、C/01と同じ乳剤と現像処理を行う。"""
import sys,subprocess,os
import cv2
from arc import *
sys.path.insert(0,str(HERE.parent/'master'))
import stock
from timeline import film
python='/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13'
frames=list(map(int,sys.argv[1:])) or list(range(724,740))
for f in frames:
    src=MASTER/f'{f:04}.png'
    assert hashlib.sha256(src.read_bytes()).hexdigest()==json.loads(src.with_suffix('.json').read_text())['sha256']
    np.save(OUT/f'raw{f}.npy',cv2.imread(str(src))[:,:,::-1])
subprocess.run([python,'-B',HERE/'response.py',*map(str,frames)],check=True,
               env={k:v for k,v in os.environ.items() if k!='PYTHONPATH'})
paths=json.loads((OUT/'paths.json').read_text())
for f in frames:
    row=json.loads((MASTER/f'{f:04}.json').read_text())
    orig=cv2.imread(str(V/f'C/01/plates/{row["G"]:04}.png'))
    def finish(raw):
        bgr=np.ascontiguousarray(raw[:,:,::-1])
        if film.opacity(f-747)>0:bgr=film.develop(bgr,f-747)
        return stock.finish(bgr,5,f)
    before=finish(np.load(OUT/f'raw{f}.npy'))
    assert np.array_equal(before,orig)
    b=finish(np.load(OUT/f'new{f}.npy'))
    info=dict(frame=f,active=True,path=paths[str(f)],negative=row['sha256'],
        original=hashlib.sha256(orig.tobytes()).hexdigest(),result=hashlib.sha256(b.tobytes()).hexdigest(),
        **power(row,paths[str(f)]))
    x,y=np.rint(np.array(info['path']['uv'])*[W,H]).astype(int)
    info['gray']=[float(cv2.cvtColor(a[y-16:y+16,x-16:x+16],cv2.COLOR_BGR2GRAY).mean()) for a in (orig,b)]
    print(f,info['gray'],flush=True)
    assert cv2.imwrite(str(OUT/f'{f:04}.png'),b)
    (OUT/f'{f:04}.json').write_text(json.dumps(info,indent=2))
    assert np.array_equal(apply(orig,f,row)[0],b)
    for stem in ('raw','new'):(OUT/f'{stem}{f}.npy').unlink()
